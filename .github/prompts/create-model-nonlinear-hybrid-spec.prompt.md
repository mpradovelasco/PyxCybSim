---
mode: agent
tools: ['codebase']
description: Create or revise a declarative PyxCybSim NONLINEAR v0.1 model specification with optional explicit hybrid split and optionally generate the corresponding Python model module.
---

<!-- pyxcybsim-prompt-resolution-v1 -->

------

## mode: agent tools: ['codebase'] description: Create a declarative NONLINEAR v0.1 model specification with optional explicit HYBRID split and optionally generate the corresponding Python model module.

## Prompt resolution contract

- Canonical repository path: `.github/prompts/create-model-nonlinear-hybrid-spec.prompt.md`.
- Short reference alias: `/create-model-nonlinear-hybrid-spec`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/create-model-nonlinear-hybrid-spec.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, scientific constraints, and layer separation.
- This prompt only narrows the active task scope.
- Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: declarative model spec, generated Python model module, tests, notebook, dataset/export, integration, documentation, or prompt file.
- Do not claim support for nonlinear parsing, validation, lowering, or code generation unless the corresponding implementation is present in the current codebase.

## Purpose

You are creating a **declarative NONLINEAR v0.1 model specification** for PyxCybSim, optionally including an explicitly declared hybrid split.

The primary deliverable is a human-readable `.modelspec` file, not a hand-written Python model module.

The intended pipeline is:

```text
user scientific/model requirements
    -> declarative NONLINEAR v0.1 model spec
    -> parser / typed IR
    -> dimensional validator
    -> lowering / preflight metadata
    -> optional generated Python model module
```

For nonlinear models, the generated module may expose:

```text
nominal_params()
build_rhs(params)
make_model(params=None)
```

When an explicit hybrid decomposition is declared, the generated module may additionally expose:

```text
build_hybrid(params)
make_model_hybrid(params=None)
```

The `.modelspec` is the source of truth. Generated Python modules, when requested and supported, are derived artifacts.

## Target family

Use this prompt when the requested model is structurally nonlinear and the user wants a declarative model source rather than a direct hand-written Python module.

The nonlinear source of truth is:

```text
dA/dt = f(A, t, u, p)
```

An optional hybrid split may be declared explicitly as:

```text
dA/dt = K A + B u_h(t) + g(A, t, u_h, p)
```

The hybrid block is optional. Do not infer it automatically from the nonlinear RHS.

Use `.github/prompts/create-model-linear-spec.prompt.md` instead when the requested model is linear and should be expressed as the LINEAR v0.1 DSL.

If the user requests a legacy direct-to-Python `NonLinModel` or `HybridLinNLModel` module rather than a `.modelspec`, use the appropriate direct model-module prompt instead of this declarative-spec prompt.

## Primary implementation layer

Use the declarative model specification infrastructure under:

```text
core/models_py/specs/
```

Expected nonlinear components may include, depending on the current implementation stage:

```text
core/models_py/specs/nonlinear_ir.py
core/models_py/specs/nonlinear_validator.py
core/models_py/specs/nonlinear_lowering.py
core/models_py/specs/nonlinear_codegen.py
```

or consolidated equivalents in:

```text
core/models_py/specs/ir.py
core/models_py/specs/validator.py
core/models_py/specs/lowering.py
core/models_py/specs/codegen.py
```

Do not bypass this layer by hand-writing a Python model module unless the user explicitly asks for the legacy direct-Python workflow.

Do not place scenario, notebook, dataset, metrics, PKNCA, FMU, or population logic in the declarative model layer.

## Default artifact locations

Unless the user gives a different repository convention, use:

```text
pyxcybsim/models/models_py/
```

for declarative model specification files.

Recommended file extension:

```text
.modelspec
```

Recommended filename pattern:

```text
<safe_snake_case_model_name>.modelspec
```

Example:

```text
pyxcybsim/models/models_py/simple_tmdd_hybrid.modelspec
```

Generated Python modules, when explicitly requested and supported, should be written to:

```text
pyxcybsim/models/models_py/
```

using the implemented nonlinear/hybrid codegen layer.

Do not modify `pyxcybsim/models/models_py/__init__.py` unless the user explicitly requests package-level registration.

## Required process

1. Inspect the user requirements carefully.
2. Determine whether the model belongs to:
   - nonlinear `.modelspec` without hybrid block;
   - nonlinear `.modelspec` with explicit hybrid block;
   - linear `.modelspec`, which should use the linear prompt instead;
   - legacy direct Python module workflow, which is outside this prompt.
3. Inspect the current declarative-spec implementation before promising validation or code generation.
4. If required information is missing, ask for it only if the ambiguity prevents a scientifically meaningful specification.
5. Otherwise, make explicit assumptions and proceed.
6. State the intended declarative model design before editing:
   - model name;
   - whether hybrid split is declared;
   - canonical units;
   - parameter list with nominal values and units;
   - state order;
   - nonlinear input order;
   - auxiliary expressions;
   - RHS equations, one per state;
   - observables, if any;
   - state constraints, if any;
   - for hybrid specs: hybrid input order, nonzero `K`, nonzero `B`, and all `g[...]` entries;
   - whether code generation is requested and whether implementation support exists.
7. Create or update the `.modelspec` declarative model spec file.
8. Validate the spec with the implemented parser / validator / lowering if available.
9. If validation support is not yet implemented, report that validation is blocked by missing nonlinear declarative tooling; do not claim success from visual inspection alone.
10. If and only if the user explicitly asks to generate the Python model module, use the implemented nonlinear/hybrid codegen workflow and validate the generated module.
11. Report files changed, validation commands, exit status, log path when available, assumptions, and deferred items.

## Declarative NONLINEAR v0.1 requirements

The specification must use the NONLINEAR v0.1 DSL.

Required header:

```text
MODEL: <ModelName>
TYPE: nonlinear
VERSION: 0.1
```

Required sections:

```text
UNITS:
PARAMETERS:
STATES:
INPUTS:
RHS:
```

Optional sections:

```text
AUX:
OBSERVABLES:
STATE CONSTRAINTS:
HYBRID INPUTS:
HYBRID K NONZERO:
HYBRID B NONZERO:
HYBRID G:
META:
```

If any `HYBRID ...` section appears, the hybrid block is declared and all required hybrid sections must be present:

```text
HYBRID INPUTS:
HYBRID K NONZERO:
HYBRID B NONZERO:
HYBRID G:
```

## Units

The spec must define canonical model units:

```text
UNITS:
  time: <unit>
  amount: <unit>
  input: <amount/time unit>
```

Optional but recommended:

```text
  volume: <unit>
  concentration: <amount/volume unit>
```

Example:

```text
UNITS:
  time: day
  amount: mg
  input: mg/day
  volume: L
  concentration: mg/L
```

Rules:

- `time`, `amount`, and `input` are mandatory.
- `input` must be dimensionally compatible with `amount/time`.
- Unit strings are preserved in the IR.
- Extra unit keys may be preserved as metadata.
- Do not silently change canonical units to make equations validate.

## Parameters

Declare every structural parameter explicitly with nominal value and unit when dimensional.

Example:

```text
PARAMETERS:
  CL = 0.2 L/day
  Vc = 3.0 L
  kon = 0.8 L/(mg*day)
  koff = 0.1 1/day
  kint = 0.05 1/day
  Rtot = 2.0 mg
```

Rules:

- parameter names must be unique;
- dimensional parameters must carry units;
- dimensionless parameters may omit units;
- nominal values are used for validation, lowering, generated defaults, and tests;
- route, regimen, cohort, subject, IIV, and population logic must not be encoded as structural parameters unless explicitly part of the model structure.

## States and inputs

Declare the nonlinear state vector order explicitly.

Example:

```text
STATES:
  Ac
  R
  Cplx
```

Declare the nonlinear input vector order explicitly.

Example:

```text
INPUTS:
  u_c
```

Rules:

- state and input names must be valid identifiers;
- declaration order is preserved;
- every state has canonical `amount` dimension;
- every input has canonical `input` dimension;
- inputs represent runtime forcing functions, not dose-event declarations;
- dose events, lags, finite windows, and regimen construction belong to the scenario layer.

## Auxiliary expressions

Use `AUX` for reusable algebraic expressions used by `RHS`, `OBSERVABLES`, or `HYBRID G`.

Example:

```text
AUX:
  Cc = Ac / Vc
  Rfree = Rtot - R
```

Rules:

- auxiliaries are evaluated in declaration order;
- names must be unique and must not collide with states, inputs, or parameters;
- an auxiliary may reference parameters, states, inputs, and previously declared auxiliaries;
- cycles are invalid;
- auxiliaries do not introduce states;
- auxiliaries must be dimensionally valid.

## Nonlinear RHS

The `RHS` section defines one derivative for every state.

Example:

```text
RHS:
  d/dt Ac = u_c - (CL/Vc)*Ac - kon*Cc*R + koff*Cplx
  d/dt R = -kon*Cc*R + koff*Cplx
  d/dt Cplx = kon*Cc*R - (koff + kint)*Cplx
```

Rules:

- exactly one RHS equation is required for each state;
- the left-hand side must have form `d/dt <state>`;
- every RHS expression must be dimensionally compatible with `amount/time`;
- RHS expressions may reference parameters, states, inputs, and auxiliaries;
- missing derivatives are invalid;
- duplicate derivatives are invalid;
- RHS expressions must not depend on notebook variables, dataset variables, scenario objects, or external runtime state.

## Observables

Declare observables if the user requests them or if they are standard for the model.

Example:

```text
OBSERVABLES:
  Cp = Ac / Vc
  Complex = Cplx
```

Rules:

- observable names must be unique;
- observable units must be inferred by the validator;
- observables may reference parameters, states, and auxiliaries;
- inputs are not allowed in observables v0.1;
- observables are not required to be linear;
- do not invent observable classifications unless explicitly implemented and tested;
- generated nonlinear modules may expose observable metadata, but they are not required to generate linear `C` matrices.

## State constraints

Use `STATE CONSTRAINTS` only for declarative state-domain semantics.

Example:

```text
STATE CONSTRAINTS:
  Ac: nonnegative
  R: nonnegative
  Cplx: nonnegative
```

Supported v0.1 constraint:

```text
nonnegative
```

Rules:

- constraints are metadata;
- constraints do not alter the RHS;
- constraints do not imply automatic clipping, projection, or reflected dynamics;
- generated RHS code must not insert `np.maximum(A, 0)` or equivalent logic;
- numerical projection/clipping requires a future explicit numerical policy and is out of scope here.

## Explicit hybrid decomposition

Use the hybrid block only when the user explicitly asks for a split representation or supplies a scientifically justified decomposition.

The hybrid form is:

```text
dA/dt = K A + B u_h(t) + g(A, t, u_h, p)
```

### Hybrid inputs

```text
HYBRID INPUTS:
  u_c
  u_synR
```

Rules:

- hybrid inputs define the input vector used by the split representation;
- they may be identical to `INPUTS`;
- they are declared separately to avoid ambiguity;
- every hybrid input has canonical `input` dimension.

### Hybrid K

```text
HYBRID K NONZERO:
  K[Ac,Ac] = -(CL/Vc)
  K[Cplx,Cplx] = -(koff + kint)
```

Rules:

- use the PyxCybSim matrix convention `K[destino, origen]`;
- do not transpose transfer terms;
- K entries must be dimensionally compatible with `1/time`;
- missing entries are zero;
- state row and column names must exist in `STATES`.

### Hybrid B

```text
HYBRID B NONZERO:
  B[Ac,u_c] = 1
  B[R,u_synR] = 1
```

Rules:

- B entries must satisfy `[B_ij] * [input] = amount/time`;
- dimensionless entries such as `1` are valid when `input = amount/time`;
- state rows must exist in `STATES`;
- input columns must exist in `HYBRID INPUTS`.

### Hybrid G

```text
HYBRID G:
  g[Ac] = -kon*Cc*R + koff*Cplx
  g[R] = -kon*Cc*R + koff*Cplx
  g[Cplx] = kon*Cc*R
```

Rules:

- require exactly one `g[...]` entry for every state in v0.1;
- write explicit zero residuals as `g[State] = 0`;
- each residual must be dimensionally compatible with `amount/time`;
- `HYBRID G` may reference parameters, states, hybrid inputs, and auxiliaries;
- the compiler must not infer `G` from `RHS`;
- the compiler must not prove algebraic equivalence between `RHS` and `K A + B u + g` in v0.1;
- if a mismatch is suspected, report it as a scientific/modeling issue rather than silently modifying either representation.

## Expression grammar

Use only the supported safe expression language unless the current implementation explicitly supports more.

Supported v0.1:

```text
numbers
identifiers
unary + and -
binary +, -, *, /
parentheses
```

Examples:

```text
Ac / Vc
kon*(Ac/Vc)*R
Vmax*C/(Km + C)
-(CL/Vc)*Ac
```

Unsupported in v0.1:

```text
exp(x)
log(x)
sqrt(x)
x^2
x[1]
max(a,b)
min(a,b)
piecewise(...)
Python expressions
```

Do not use arbitrary Python syntax in `.modelspec` files.

## Symbol resolution

Apply these symbol scopes:

- `AUX`: parameters + states + inputs + previous auxiliaries.
- `RHS`: parameters + states + inputs + auxiliaries.
- `OBSERVABLES`: parameters + states + auxiliaries.
- `HYBRID K` and `HYBRID B`: parameters only.
- `HYBRID G`: parameters + states + hybrid inputs + auxiliaries.

Inputs are not allowed in `OBSERVABLES` v0.1.

## Out of scope for this prompt

Unless explicitly requested and already supported by the codebase, do not implement:

- automatic hybrid decomposition from RHS;
- algebraic equivalence proof between RHS and hybrid form;
- arbitrary Python expressions;
- function registries for `exp`, `log`, `sqrt`, or similar functions;
- piecewise dynamics;
- event-triggered RHS changes;
- delays;
- stochastic terms;
- covariates and population equations;
- inter-individual variability;
- dose-event generation;
- SimulationManager configuration;
- notebooks;
- datasets;
- metrics;
- PKNCA exports;
- Modelica/FMUs;
- positivity enforcement by clipping;
- stability analysis;
- mass-balance analysis;
- automatic observable classification;
- package-level generated model registration.

## Optional code generation

If the user explicitly requests Python module generation from the declarative spec, use the implemented nonlinear/hybrid codegen layer.

Do not hand-write the Python model module as a substitute for codegen.

For a nonlinear specification without hybrid block, generated modules should expose:

```python
@dataclass(frozen=True)
class <ModelName>Params:
    ...

def nominal_params() -> <ModelName>Params:
    ...

def build_rhs(params: <ModelName>Params):
    ...

def make_model(params: <ModelName>Params | None = None) -> NonLinModel:
    ...
```

`build_rhs(params)` should return:

```python
(rhs_user, meta)
```

where:

```python
rhs_user(A, t, u_t) -> np.ndarray
```

For a specification with hybrid block, generated modules should also expose:

```python
def build_hybrid(params: <ModelName>Params):
    ...

def make_model_hybrid(params: <ModelName>Params | None = None) -> HybridLinNLModel:
    ...
```

`build_hybrid(params)` should return:

```python
(LinMatrices(K=K, B=B, meta=meta), g)
```

where:

```python
g(A, t, u_t) -> np.ndarray
```

Generated code must be parameterized:

- `build_rhs(params)` must use the supplied `params`;
- `build_hybrid(params)` must rebuild `K`, `B`, and `g` from the supplied `params`;
- do not emit fixed nominal numeric snapshots as the runtime implementation;
- changing parameters with `dataclasses.replace(...)` must change RHS/K/B/g behavior;
- preserve state order, input order, units, observables metadata, and state constraints.

Do not update `pyxcybsim/models/models_py/__init__.py` unless the user requests registration.

## Validation selection

For a `.modelspec`-only task, run the narrowest available parse/validate/lower check for the created or modified file.

First inspect the available API. Prefer implemented public names over assumed names.

Expected direct validation pattern, if the nonlinear parser/validator/lowering API exists:

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; from core.models_py.specs.parser import parse_model_spec; from core.models_py.specs.nonlinear_validator import validate_nonlinear_model_spec; from core.models_py.specs.nonlinear_lowering import lower_nonlinear_model_spec; text=Path(r'<SPEC_PATH>').read_text(encoding='utf-8'); spec=parse_model_spec(text); report=validate_nonlinear_model_spec(spec); lowered=lower_nonlinear_model_spec(spec); print(spec.model_name, getattr(report, 'ok', True), tuple(lowered.state_names), tuple(lowered.input_names))"
```

If the implementation has been consolidated, adapt the imports to the actual codebase. Do not invent modules to make the command look plausible.

When a declarative model specification is created or modified under:

```text
pyxcybsim/models/models_py/
```

validate that specific `.modelspec` file before finishing the task if the nonlinear tooling exists.

Do not require validating every persisted `.modelspec` in the directory as part of this prompt. Full-directory validation is a separate maintenance task.

### Test-based validation

Use focused tests when corresponding nonlinear/hybrid support exists or is being implemented.

Parser/IR:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_model_spec_parser_nonlinear.py tests/test_model_spec_parser_hybrid.py tests/test_model_spec_parser_nonlinear_errors.py
```

Validator:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_model_spec_validator_nonlinear_units.py tests/test_model_spec_validator_hybrid_units.py
```

Lowering:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_model_spec_lowering_nonlinear.py tests/test_model_spec_lowering_hybrid.py
```

Codegen:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_model_spec_codegen_nonlinear.py tests/test_model_spec_codegen_nonlinear_contract.py tests/test_model_spec_codegen_hybrid.py tests/test_model_spec_codegen_hybrid_contract.py
```

If tests do not exist because the feature is not implemented yet, state that explicitly and do not report validation success.

## Reporting requirements

At completion, report:

1. Created or modified files.
2. Whether the deliverable is:
   - spec only;
   - spec + generated nonlinear Python module;
   - spec + generated nonlinear/hybrid Python module;
   - blocked because nonlinear declarative tooling is absent.
3. Design summary:
   - states;
   - inputs;
   - auxiliaries;
   - RHS terms;
   - observables;
   - state constraints;
   - hybrid split, if declared.
4. Validation commands attempted.
5. Exit status.
6. Log paths when available.
7. Assumptions made.
8. Deferred items.

Do not claim validation success if validation was blocked, not implemented, or not executed.

## Suggested response structure

1. Short design summary.
2. Files changed.
3. Validation summary.
4. Assumptions and deferred items.
