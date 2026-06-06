# Declarative Nonlinear and Hybrid Model Specification v0.1

## 1. Purpose

This document defines the first declarative specification contract for nonlinear and optional hybrid PyxCybSim model definitions.

The goal is to extend the existing declarative model layer from LINEAR v0.1 to NONLINEAR v0.1 while preserving the same architectural separation:

```text
.modelspec
  -> parser / typed IR
  -> dimensional validation
  -> lowering / preflight metadata
  -> code generation
  -> runtime model module
```

For nonlinear models, the generated Python module may expose:

```text
nominal_params()
build_rhs(params)
make_model(params=None)
```

and, when a hybrid decomposition is declared:

```text
build_hybrid(params)
make_model_hybrid(params=None)
```

The hybrid representation is optional and must be explicitly declared. The compiler must not infer a hybrid decomposition automatically from the nonlinear RHS.

## 2. Architectural position

The nonlinear declarative layer belongs to:

```text
core/models_py/specs/
```

It is part of the model-definition infrastructure. It must remain separate from:

```text
core/scenarios/
core/metrics/
core/models_r/
notebooks
datasets
```

The declarative model specification describes structural model equations, units, parameters, states, inputs, observables, and optionally a hybrid split form. It must not encode study design, dosing regimens, cohorts, population variability, PKNCA export, metrics, or notebook-specific analysis.

## 3. Transitional implementation strategy

For initial development, nonlinear support should be implemented in separate modules:

```text
core/models_py/specs/nonlinear_ir.py
core/models_py/specs/nonlinear_validator.py
core/models_py/specs/nonlinear_lowering.py
core/models_py/specs/nonlinear_codegen.py
```

This separation reduces risk while the nonlinear contract is being validated.

However, the implementation must be designed for a later consolidation into the existing modules:

```text
core/models_py/specs/ir.py
core/models_py/specs/validator.py
core/models_py/specs/lowering.py
core/models_py/specs/codegen.py
```

To facilitate that later fusion:

1. Reuse existing common dataclasses where appropriate:
   - `UnitSpec`
   - `ParameterSpec`
   - `ObservableSpec`
   - `MatrixEntrySpec`
   - expression AST nodes
2. Use names that can be moved directly:
   - `NonlinearModelSpec`
   - `AuxSpec`
   - `RhsSpec`
   - `HybridSpec`
   - `GEntrySpec`
   - `LoweredNonlinearModelSpec`
   - `LoweredHybridSpec`
   - `validate_nonlinear_model_spec`
   - `lower_nonlinear_model_spec`
   - `generate_nonlinear_model_source`
3. Avoid duplicate expression AST implementations.
4. Avoid independent parser grammars when the existing expression parser is sufficient.
5. Keep public APIs parallel to the linear ones.

The separation is therefore an implementation staging strategy, not a long-term conceptual split.

## 4. Model kinds

The declarative parser must eventually support:

```text
TYPE: linear
TYPE: nonlinear
```

For this specification, only `TYPE: nonlinear` is defined.

The model may optionally include a hybrid decomposition. The hybrid form is not a separate `TYPE`; it is an optional section inside a nonlinear specification.

Rationale:

```text
TYPE: nonlinear
```

means the model source of truth is a nonlinear RHS. A hybrid decomposition, when present, is an additional compatible runtime representation of the same model family.

## 5. Header

A nonlinear specification must start with:

```text
MODEL: <ModelName>
TYPE: nonlinear
VERSION: 0.1
```

Rules:

- `MODEL` must be a valid identifier.
- `TYPE` must be exactly `nonlinear`.
- `VERSION` must be exactly `0.1`.
- Unknown model types must be rejected.
- The header must appear before body sections.

## 6. Required and optional sections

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

If any `HYBRID ...` section appears, the hybrid block is considered declared. In that case, all required hybrid sections must be present:

```text
HYBRID INPUTS:
HYBRID K NONZERO:
HYBRID B NONZERO:
HYBRID G:
```

## 7. Canonical units

The `UNITS` section defines canonical model units.

Required:

```text
UNITS:
  time: <unit>
  amount: <unit>
  input: <amount/time unit>
```

Recommended:

```text
  volume: <unit>
  concentration: <amount/volume unit>
```

Rules:

- `time`, `amount`, and `input` are mandatory.
- `input` must be dimensionally compatible with `amount/time`.
- Units are parsed by the validator, not by the parser.
- Unit strings are preserved in the IR.
- Extra unit keys may be preserved as metadata.

Example:

```text
UNITS:
  time: day
  amount: mg
  input: mg/day
  volume: L
  concentration: mg/L
```

## 8. Parameters

The `PARAMETERS` section declares nominal scalar parameters.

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

- Each parameter must have a unique name.
- A parameter without unit is dimensionless.
- A dimensional parameter must carry a unit string.
- Values are nominal values used for validation, lowering, generated defaults, and tests.
- Route, regimen, cohort, subject, and population logic must not be encoded as structural parameters unless explicitly part of the structural model.

## 9. States and inputs

The `STATES` section declares the nonlinear state vector order.

Example:

```text
STATES:
  Ac
  R
  Cplx
```

The `INPUTS` section declares the nonlinear input vector order.

Example:

```text
INPUTS:
  u_c
```

Rules:

- State and input names must be valid identifiers.
- Declaration order is preserved.
- Every state has dimension `amount`.
- Every input has dimension `input`.
- Inputs represent runtime forcing functions, not dose-event declarations.
- Dose-event construction belongs to the scenario layer.

## 10. Auxiliary expressions

The optional `AUX` section defines named expressions used by `RHS`, `OBSERVABLES`, or `HYBRID G`.

Example:

```text
AUX:
  Cc = Ac / Vc
  Rfree = Rtot - R
```

Rules:

- Auxiliaries are evaluated in declaration order.
- Auxiliary names must be unique and must not collide with states, inputs, or parameters.
- An auxiliary may reference:
  - parameters;
  - states;
  - inputs;
  - previously declared auxiliaries.
- Cycles are invalid.
- Auxiliaries do not introduce new states.
- Auxiliaries must not silently change units.

## 11. Nonlinear RHS

The `RHS` section defines the nonlinear state derivatives.

Example:

```text
RHS:
  d/dt Ac = u_c - (CL/Vc)*Ac - kon*(Ac/Vc)*R + koff*Cplx
  d/dt R = -kon*(Ac/Vc)*R + koff*Cplx
  d/dt Cplx = kon*(Ac/Vc)*R - (koff + kint)*Cplx
```

Rules:

- Exactly one RHS equation is required for each state.
- The left-hand side must have form:

```text
d/dt <state>
```

- The expression on the right-hand side must have dimension `amount/time`.
- The RHS may reference:
  - parameters;
  - states;
  - inputs;
  - auxiliaries.
- Missing state derivatives are invalid.
- Duplicate derivatives are invalid.
- RHS expressions are structural model equations and must not depend on notebook variables, dataset variables, or scenario-specific objects.

## 12. Observables

The optional `OBSERVABLES` section defines named model outputs.

Example:

```text
OBSERVABLES:
  Cp = Ac / Vc
  Complex = Cplx
```

Rules:

- Observable names must be unique.
- Observable units must be inferred by the validator.
- Observables may reference:
  - parameters;
  - states;
  - auxiliaries.
- Inputs are not allowed in observables v0.1.
- Observables are not required to be linear.
- Observable classification is out of scope for v0.1 unless implemented explicitly later.
- Generated nonlinear modules may expose observable metadata, but they are not required to generate linear `C` matrices.

## 13. Explicit state constraints

The optional `STATE CONSTRAINTS` section declares intended state-domain semantics.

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

- Constraints are declarative metadata.
- They do not alter the RHS.
- They do not imply automatic clipping or projection.
- They may be stored in generated module metadata.
- They may be used by future validators, simulation managers, or notebooks to warn about invalid trajectories.

The compiler must not silently insert:

```python
np.maximum(A, 0)
```

or any equivalent clipping logic.

If numerical projection or clipping is desired, it must be introduced by a future explicit numerical policy, not inferred from state constraints.

## 14. Hybrid decomposition

The optional hybrid block declares an explicit split representation:

```text
dA/dt = K A + B u_h(t) + g(A, t, u_h, p)
```

This is intended for `HybridLinNLModel` and split-ZOH simulation.

The hybrid block is optional. If absent, the generated module exposes only the nonlinear `NonLinModel` interface.

### 14.1 Hybrid inputs

Example:

```text
HYBRID INPUTS:
  u_c
  u_synR
```

Rules:

- Hybrid inputs define the input vector used by the split representation.
- They may be identical to `INPUTS`, but are declared separately to avoid ambiguity.
- Hybrid inputs have canonical input dimension `amount/time`.

### 14.2 Hybrid K

Example:

```text
HYBRID K NONZERO:
  K[Ac,Ac] = -(CL/Vc)
  K[Cplx,Cplx] = -(koff + kint)
```

Rules:

- Entries use the same convention as the linear DSL:

```text
K[destino, origen]
```

- K entries must have dimension `1/time`.
- Missing entries are zero.
- State row and column names must exist in `STATES`.

### 14.3 Hybrid B

Example:

```text
HYBRID B NONZERO:
  B[Ac,u_c] = 1
  B[R,u_synR] = 1
```

Rules:

- B entries must satisfy:

```text
[B_ij] * [input] = amount/time
```

- If `input = amount/time`, dimensionless entries such as `1` are valid.
- State rows must exist in `STATES`.
- Input columns must exist in `HYBRID INPUTS`.

### 14.4 Hybrid G

Example:

```text
HYBRID G:
  g[Ac] = -kon*(Ac/Vc)*R + koff*Cplx
  g[R] = -kon*(Ac/Vc)*R + koff*Cplx
  g[Cplx] = kon*(Ac/Vc)*R
```

Rules:

- Each `g[<state>]` expression defines the additive nonlinear residual for that state.
- Each expression must have dimension `amount/time`.
- In v0.1, require exactly one `g[...]` entry for every state. If a residual is zero, write it explicitly:

```text
g[Ap] = 0
```

- `HYBRID G` may reference:
  - parameters;
  - states;
  - hybrid inputs;
  - auxiliaries.
- The compiler must not try to infer `G` from the RHS.
- The compiler must not prove algebraic equivalence between `RHS` and `K A + B u + g` in v0.1.

## 15. Metadata

The optional `META` section stores string metadata.

Example:

```text
META:
  family = simple_tmdd
  coordinate_system = amount
  notes = nonlinear TMDD with optional split representation
```

Rules:

- Metadata must not affect parser, validator, lowering, or generated numerical semantics.
- Metadata may be copied to generated module metadata.

## 16. Expression grammar

The nonlinear v0.1 expression language should initially reuse the existing safe expression AST.

Supported:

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

Rationale:

- Products and rational expressions already cover many PK/PD and TMDD models.
- Functions require additional dimensional-domain rules.
- Arbitrary Python syntax would break safety and reproducibility.

Future versions may add a controlled function registry with explicit dimensional rules.

## 17. Symbol resolution

For nonlinear `AUX`:

```text
parameters + states + inputs + previous auxiliaries
```

For nonlinear `RHS`:

```text
parameters + states + inputs + auxiliaries
```

For `OBSERVABLES`:

```text
parameters + states + auxiliaries
```

Inputs are not allowed in observables v0.1.

For `HYBRID K` and `HYBRID B`:

```text
parameters only
```

For `HYBRID G`:

```text
parameters + states + hybrid inputs + auxiliaries
```

If `HYBRID INPUTS` equals `INPUTS`, the same names may be reused.

## 18. Dimensional validation

The validator must infer units recursively over the expression AST.

Rules:

- `NumberExpr` is dimensionless.
- `SymbolExpr` uses the unit assigned by symbol context.
- Unary operators preserve units.
- Multiplication multiplies units.
- Division divides units.
- Addition and subtraction require compatible units.

Required checks:

1. Canonical units parse correctly.
2. `input` is compatible with `amount/time`.
3. Parameter units parse correctly.
4. Every RHS expression is compatible with `amount/time`.
5. Every observable expression has an inferred unit.
6. Every `HYBRID K` entry is compatible with `1/time`.
7. Every `HYBRID B` entry is compatible with `amount/(input*time)`.
8. Every `HYBRID G` expression is compatible with `amount/time`.
9. Auxiliary expressions are dimensionally valid and acyclic.
10. State constraints reference existing states.

Dimensional validation must not evaluate model trajectories.

## 19. Lowering / preflight semantics

Nonlinear lowering differs from linear lowering.

It should not produce a complete numeric global RHS because the RHS depends on runtime `A`, `t`, and `u`.

Instead, lowering should produce a validated pre-codegen representation:

```text
LoweredNonlinearModelSpec
```

containing:

```text
model_name
version
units
parameter values and units
state_names
input_names
aux order
rhs order
observable units
state constraints
hybrid metadata if declared
```

If a hybrid block exists, lowering may also produce nominal numeric:

```text
K
B
```

for validation and tests.

The lowering layer must not create:

```text
NonLinModel
HybridLinNLModel
LinMatrices
SimulationManager
notebooks
datasets
metrics
```

## 20. Generated nonlinear module contract

For a nonlinear specification without hybrid block, generated source should expose:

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

The generated RHS must:

- accept state magnitudes in canonical amount units;
- accept time magnitude in canonical time units;
- accept input magnitudes in canonical input units;
- return derivative magnitudes in `amount/time`;
- preserve state order;
- preserve input order;
- remain parameterized.

Changing parameters must change the RHS behavior.

## 21. Generated hybrid module contract

If the spec declares a hybrid block, the generated module must also expose:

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

The generated hybrid form must:

- build `K` and `B` from params each time;
- build `g` from params each time;
- not hard-code nominal numeric snapshots;
- store state/input/unit metadata;
- use the declared `HYBRID INPUTS`;
- return `g` magnitudes in `amount/time`.

## 22. Generated module metadata

Generated nonlinear metadata should include at least:

```python
meta = {
    "model": <model_name>,
    "model_kind": "nonlinear",
    "state_names": (...),
    "input_names": (...),
    "t_unit": p.t_unit,
    "A_unit": p.A_unit,
    "u_unit": p.u_unit,
    "observable_units": {...},
    "state_constraints": {...},
}
```

For hybrid metadata:

```python
meta = {
    "model": <model_name>,
    "model_kind": "hybrid",
    "state_names": (...),
    "input_names": (...),
    "t_unit": p.t_unit,
    "A_unit": p.A_unit,
    "u_unit": p.u_unit,
    "observable_units": {...},
    "state_constraints": {...},
}
```

If volume or concentration units are declared, they should be preserved when useful.

## 23. Numerical positivity policy

State positivity is a semantic property, not an automatic numerical operation.

The declaration:

```text
STATE CONSTRAINTS:
  Ac: nonnegative
```

means:

```text
Ac is intended to be nonnegative.
```

It does not mean:

```text
Ac = max(Ac, 0)
```

The generated RHS must not clip states by default.

Future versions may introduce explicit numerical policy sections such as:

```text
NUMERICS:
  state_projection: none
```

or:

```text
NUMERICS:
  state_projection: clip_nonnegative
```

but this is out of scope for v0.1.

## 24. Example: nonlinear model without hybrid

```text
MODEL: SimpleTMDD
TYPE: nonlinear
VERSION: 0.1

UNITS:
  time: day
  amount: mg
  input: mg/day
  volume: L
  concentration: mg/L

PARAMETERS:
  CL = 0.2 L/day
  Vc = 3.0 L
  kon = 0.8 L/(mg*day)
  koff = 0.1 1/day
  kint = 0.05 1/day
  Rtot = 2.0 mg

STATES:
  Ac
  R
  Cplx

INPUTS:
  u_c

AUX:
  Cc = Ac / Vc

RHS:
  d/dt Ac = u_c - (CL/Vc)*Ac - kon*Cc*R + koff*Cplx
  d/dt R = -kon*Cc*R + koff*Cplx
  d/dt Cplx = kon*Cc*R - (koff + kint)*Cplx

OBSERVABLES:
  Cp = Ac / Vc
  Complex = Cplx

STATE CONSTRAINTS:
  Ac: nonnegative
  R: nonnegative
  Cplx: nonnegative

META:
  family = simple_tmdd
  coordinate_system = amount
```

## 25. Example: nonlinear model with explicit hybrid block

```text
MODEL: SimpleTMDDHybrid
TYPE: nonlinear
VERSION: 0.1

UNITS:
  time: day
  amount: mg
  input: mg/day
  volume: L
  concentration: mg/L

PARAMETERS:
  CL = 0.2 L/day
  Vc = 3.0 L
  kon = 0.8 L/(mg*day)
  koff = 0.1 1/day
  kint = 0.05 1/day

STATES:
  Ac
  R
  Cplx

INPUTS:
  u_c

AUX:
  Cc = Ac / Vc

RHS:
  d/dt Ac = u_c - (CL/Vc)*Ac - kon*Cc*R + koff*Cplx
  d/dt R = -kon*Cc*R + koff*Cplx
  d/dt Cplx = kon*Cc*R - (koff + kint)*Cplx

OBSERVABLES:
  Cp = Ac / Vc
  Complex = Cplx

STATE CONSTRAINTS:
  Ac: nonnegative
  R: nonnegative
  Cplx: nonnegative

HYBRID INPUTS:
  u_c

HYBRID K NONZERO:
  K[Ac,Ac] = -(CL/Vc)
  K[Cplx,Cplx] = -(koff + kint)

HYBRID B NONZERO:
  B[Ac,u_c] = 1

HYBRID G:
  g[Ac] = -kon*Cc*R + koff*Cplx
  g[R] = -kon*Cc*R + koff*Cplx
  g[Cplx] = kon*Cc*R

META:
  family = simple_tmdd
  coordinate_system = amount
  hybrid_note = explicit split decomposition
```

## 26. Out of scope for v0.1

The following are out of scope:

- automatic hybrid decomposition from RHS;
- algebraic equivalence proof between RHS and hybrid form;
- arbitrary Python expressions;
- function registry for `exp`, `log`, `sqrt`, etc.;
- piecewise dynamics;
- event-triggered RHS changes;
- delays;
- stochastic terms;
- covariates and population equations;
- inter-individual variability;
- dose-event generation;
- SimulationManager configuration;
- metrics computation;
- PKNCA export;
- notebook generation;
- positivity enforcement by clipping;
- stability analysis;
- mass-balance analysis;
- automatic observable classification.

## 27. Testing roadmap

The implementation should follow the same staged pattern used for the linear declarative layer.

### Phase 1: Parser + IR

Test files:

```text
tests/test_model_spec_parser_nonlinear.py
tests/test_model_spec_parser_hybrid.py
tests/test_model_spec_parser_nonlinear_errors.py
```

Required coverage:

- parse nonlinear spec;
- parse nonlinear spec with hybrid block;
- preserve state/input/RHS order;
- reject missing RHS state;
- reject duplicate RHS;
- reject duplicate auxiliaries;
- reject invalid hybrid entries;
- preserve state constraints;
- keep linear parser behavior unchanged.

### Phase 2: Parser/IR hardening

Required coverage:

- immutable IR dataclasses;
- lightweight imports;
- errors include line/section context;
- `TYPE: linear` still works;
- `TYPE: nonlinear` works;
- unsupported expression syntax rejected.

### Phase 3: Dimensional validator

Test files:

```text
tests/test_model_spec_validator_nonlinear_units.py
tests/test_model_spec_validator_hybrid_units.py
```

Required coverage:

- valid RHS dimensions;
- invalid RHS dimensions rejected;
- valid observables;
- invalid observable additions rejected;
- valid hybrid K/B/G;
- invalid hybrid K dimension rejected;
- invalid hybrid B dimension rejected;
- invalid hybrid G dimension rejected;
- auxiliary unit mismatch rejected;
- auxiliary cycles rejected.

### Phase 4: Lowering / preflight

Test files:

```text
tests/test_model_spec_lowering_nonlinear.py
tests/test_model_spec_lowering_hybrid.py
```

Required coverage:

- metadata preservation;
- nominal parameter unit conversion;
- hybrid K/B nominal shapes and values;
- state/input order;
- no runtime model objects created.

### Phase 5: Nonlinear codegen

Test files:

```text
tests/test_model_spec_codegen_nonlinear.py
tests/test_model_spec_codegen_nonlinear_contract.py
```

Required coverage:

- generated source compiles;
- generated module imports;
- `nominal_params()` works;
- `build_rhs()` works;
- `make_model()` returns `NonLinModel`;
- `rhs_user(A,t,u)` returns expected vector;
- changing params changes RHS;
- generated line length is controlled.

### Phase 6: Hybrid codegen

Test files:

```text
tests/test_model_spec_codegen_hybrid.py
tests/test_model_spec_codegen_hybrid_contract.py
```

Required coverage:

- `build_hybrid()` exists when hybrid block is declared;
- `make_model_hybrid()` exists when hybrid block is declared;
- neither exists when hybrid block is absent, unless intentionally omitted by policy;
- `K/B` shapes and values match expected nominal values;
- `g(A,t,u)` returns expected residual;
- changing params changes `K/B/g`;
- generated module remains deterministic.

## 28. Validation commands

For parser/IR tests:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_model_spec_parser_nonlinear.py tests/test_model_spec_parser_hybrid.py tests/test_model_spec_parser_nonlinear_errors.py
```

For validator tests:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_model_spec_validator_nonlinear_units.py tests/test_model_spec_validator_hybrid_units.py
```

For lowering tests:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_model_spec_lowering_nonlinear.py tests/test_model_spec_lowering_hybrid.py
```

For codegen tests:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_model_spec_codegen_nonlinear.py tests/test_model_spec_codegen_hybrid.py
```

A full declarative-spec regression run should include the existing linear test files as well.

## 29. Later consolidation task

After nonlinear and hybrid support is validated, perform a dedicated consolidation task.

Goal:

```text
temporary nonlinear modules
  -> unified declarative-spec modules
```

Possible final structure:

```text
core/models_py/specs/ir.py
core/models_py/specs/parser.py
core/models_py/specs/validator.py
core/models_py/specs/lowering.py
core/models_py/specs/codegen.py
```

Rules for consolidation:

- no semantic changes;
- no DSL changes;
- no generated-source changes except import paths if needed;
- preserve public APIs;
- preserve all linear tests;
- preserve all nonlinear/hybrid tests;
- preserve lightweight import contract;
- keep dispatch explicit by model kind.

The consolidation must be treated as a refactor-only step.