# V0.9.1 Phase 1 Design Audit - Safe Algebraic Expressions

## 1. Current Expression Mechanisms

The repository currently has two separate expression stories.

In `.modelspec`, `core/models_py/specs/expressions.py` defines a small custom AST:

- `NumberExpr`
- `SymbolExpr`
- `UnaryExpr`
- `BinaryExpr`

The parser is recursive descent and accepts only real numeric literals, identifiers, parentheses, unary `+/-`, and binary `+ - * /`. It does not use Python `eval`, does not parse function calls, does not parse indexing, and does not parse powers. Model-spec validation and lowering then apply symbol checks, unit inference, and numeric matrix lowering where appropriate.

In `.experimentspec`, population parameter equations already have an expression-like mechanism:

- source text is stored in immutable `ExpressionDecl`;
- parser/validator restrict characters, function names, references, and callable-like syntax;
- materialization parses the source with `ast.parse(..., mode="eval")`;
- evaluation walks a restricted Python AST manually;
- allowed operators include `+ - * / **`;
- allowed functions are `exp`, `log`, `sqrt`, `min`, `max`, and `clip`;
- quantity literals such as `70 kg` are rewritten before AST parsing.

This is not Python `eval`, but it is a separate grammar from `.modelspec` and it stores source strings rather than a purpose-built experiment expression AST.

Other `.experimentspec` mechanisms are expression-like but not general algebra:

- parameter overrides: literal scalar or quantity strings;
- study grids and absolute dose assignments: literal symbol lists and explicit symbol references;
- compact regimens and dynamic primitives: literal times, amounts, rates, target names, and units;
- residual error: literal sigma quantities/scalars and literal seed;
- IOV: literal interval bounds, explicit `Normal(mean, sigma)`, explicit target parameter, explicit transform;
- metrics: literal options, explicit source references, explicit variables, explicit dose quantities;
- summaries: explicit source references, `VALUE`/`OBS_VALUE`, literal statistic names, literal group columns;
- dynamic exports: explicit `value_column`, explicit `events`, and narrow `target_cmt = {target: positive_integer}` maps.

These are mostly literal-only, symbol-reference, or quantity-literal mechanisms. They do not provide general expressions and should stay that way until a safe expression layer exists.

## 2. Relationship to `.modelspec` Expressions

Directly reusing the `.modelspec` expression AST as-is is not sufficient for `.experimentspec` because current population equations already rely on:

- selected functions;
- exponentiation;
- quantity literals;
- unit symbols;
- population-specific namespaces such as theta, covariates, and random effects.

Defining an unrelated second grammar would also be risky. It would make model and experiment algebra drift over time and would complicate validation, GUI editing, source rendering, and user documentation.

Recommended architecture:

```text
Define an experiment-expression AST/subset in core/scenarios/experiment_specs.
Reuse the design style and tests of core/models_py/specs/expressions.py.
Do not reuse Python AST as the persisted IR.
Share parser concepts where possible, but keep model RHS semantics separate.
```

The experiment expression AST should be explicitly scoped to experiment-layer data transformations and population materialization. It must never mutate or redefine model dynamics.

## 3. Candidate `.experimentspec` Expression Domains

Recommended classification:

| Domain | Recommendation | Reason |
| --- | --- | --- |
| Population parameter equations | Support first | Already exists; should be regularized into AST/parser/evaluator. |
| Covariate transformations | Defer | Needs namespace and unit policy; can build on population equation work. |
| Dataset derived columns | Defer | Requires vectorization, column namespace, output units, and schema policy. |
| Declarative extractors | Reject for now | Risks observable inference and model/runtime coupling. |
| Summary post-processing | Defer | Needs clear artifact schema and statistic-unit policy. |
| Dose-grid transformations | Defer | Dose semantics are scientifically sensitive. |
| Residual-error scale expressions | Defer | Needs row-level units and clear clean/observed value policy. |
| IOV covariate-dependent scale expressions | Defer | Needs executable IOV covariance/parameter semantics. |
| Export column derivations | Defer | Avoid hidden PKNCA/NONMEM semantics. |
| Conditional flags/filters | Reject for V0.9.1 | Requires boolean grammar, comparison semantics, and data filtering policy. |

## 4. Recommended V0.9.1 Scope

V0.9.1 should be limited to making the existing population parameter expression mechanism explicit, typed, and testable.

Recommended first executable scope after this audit:

```text
Population parameter scalar expressions only.
```

The goal is not to add new user-facing power. The goal is to replace the current source-string plus restricted Python-AST evaluator with a custom experiment-expression AST, parser, validator, lowering descriptor, and pure interpreter that preserves current accepted behavior.

All dataset, metric, summary, dose, residual-error, IOV, and export expression domains should remain deferred.

## 5. Explicit Non-Goals

V0.9.1 must not introduce:

- arbitrary Python;
- `eval` or `exec`;
- lambdas or callables;
- imports;
- attribute access;
- indexing into runtime objects;
- mutation;
- loops;
- conditionals;
- user-defined functions;
- file, network, or process access;
- random number generation inside expressions;
- solver calls;
- model RHS changes;
- dynamic event generation from expressions;
- route/F/bioavailability inference;
- dose normalization;
- dataset filters;
- derived export columns;
- summary expressions;
- noisy metric expressions.

## 6. Minimal Grammar Proposal

Recommended initial grammar:

```text
expr        := sum
sum         := product (("+" | "-") product)*
product     := power (("*" | "/") power)*
power       := unary ("**" unary)?
unary       := ("+" | "-") unary | call_or_atom
call_or_atom:= NAME "(" args ")" | atom
args        := expr ("," expr)*
atom        := NUMBER | QUANTITY | SYMBOL | "(" expr ")"
```

Allowed operators:

- unary `+` and `-`;
- binary `+`, `-`, `*`, `/`;
- exponentiation `**`, with tight restrictions.

Power policy:

- Allow exponentiation only where the exponent is dimensionless.
- For unit-bearing bases, require either an integer literal exponent or a dimensionally safe rule accepted by validation.
- Keep `^` as an accepted source alias for `**` only for backward compatibility with population equations.

Allowed functions for population parameter expressions only:

- `exp`
- `log`
- `sqrt`
- `min`
- `max`
- `clip`

Function support should not be global. Each expression domain must opt in to functions explicitly. Comparison, logical, and conditional expressions should remain deferred.

## 7. Namespace and Symbol Policy

Each expression domain must provide an explicit symbol namespace.

Initial population parameter expression namespaces:

- theta names;
- covariate names;
- random-effect names;
- unit names from declared units and covariate/theta units;
- allowed function names.

Recommended future namespace style:

```text
theta.CL_pop
covariate.WT
eta.eta_CL
parameter.CL
meta.arm
column.VALUE
column.OBS_VALUE
```

However, dotted names should not be enabled until the parser, diagnostics, and collision rules are explicit. The current population syntax uses flat names and rejects dotted attribute-like syntax, which should be preserved in V0.9.1 phase 2.

Collision rules:

- unknown symbols reject during validation;
- symbol names must not collide with function names;
- domain symbols must not shadow units silently;
- dataset-column namespaces must be explicit if ever supported;
- no fallback to states, outputs, observables, route names, event tags, or comments.

## 8. Unit/Dimensional Policy

Population scalar expressions:

- Quantity literals may be allowed for backward compatibility.
- Addition/subtraction require compatible units.
- Multiplication/division compose units.
- `exp`, `log`, and dimensionless exponents require dimensionless arguments.
- `sqrt` should apply only when the unit exponent can be represented safely.
- `min`, `max`, and `clip` require mutually compatible argument units.
- The resulting parameter value must be compatible with the model parameter target when bound/materialized.

Deferred domains need separate policies:

- Dataset derived columns require explicit output unit.
- Summary expressions require statistic/unit propagation rules.
- Dose transformations must require amount-compatible results and explicit dose semantics.
- Residual-error sigma expressions must be compatible with the target variable unit.
- IOV scale expressions must be dimensionless unless an additive transform is explicitly designed.

No expression implementation should silently strip units.

## 9. Validation/Lowering/Evaluation Policy

Required layer behavior:

- Parser parses source to immutable expression AST only.
- Static validation checks node types, operators, function names, expression depth, and obvious syntax.
- Domain validation checks symbols, namespaces, target compatibility, and unit constraints.
- Lowering preserves immutable expression descriptors and normalized source rendering.
- Evaluation happens only in the correct runtime/data context.
- No simulation occurs in parse, validation, or lowering.

Evaluation policy:

- Use a pure interpreter over the custom AST.
- Do not use Python `eval`.
- Avoid Python AST for long-term persisted expression semantics.
- Evaluation must be deterministic and side-effect-free.
- Domain errors such as divide-by-zero, non-finite results, invalid log/sqrt inputs, or incompatible units must raise clear diagnostics.
- Population parameter expressions should be scalar-only in the first implementation.
- Dataset vectorization should remain deferred.

## 10. Security Model

The safe expression layer must guarantee:

- no `eval`/`exec`;
- no imports;
- no arbitrary attribute access;
- no object traversal;
- no indexing/subscript access;
- no comprehensions;
- no lambdas;
- no user callables;
- no file/network/process access;
- no RNG access;
- bounded expression depth and token count;
- finite numeric results unless a domain explicitly permits missing values;
- deterministic source rendering for provenance and tests.

The expression interpreter should receive plain scalar values and unit objects, never live model objects, solver objects, DataFrames, runtime managers, or arbitrary Python instances.

## 11. Future Implementation Plan

Recommended phased sequence:

```text
V0.9.1 phase 2:
  Add experiment expression AST/parser/source renderer.
  Keep it inert.
  Add parser and security tests.

V0.9.1 phase 3:
  Migrate population parameter expressions to the AST.
  Preserve current accepted syntax and behavior.
  Replace Python AST materialization evaluator with custom interpreter.

V0.9.1 phase 4:
  Add unit/dimension validation hardening for population expressions.
  Validate target model parameter compatibility where model binding has enough data.

V0.9.1 closure:
  Audit regression, provenance, security, and layer boundaries.
```

Possible later phases, not part of V0.9.1 unless explicitly accepted:

- dataset derived columns;
- covariate transformations;
- residual-error sigma expressions;
- IOV covariate-dependent expressions;
- summary post-processing;
- export column derivations.

## 12. Test Plan

Future tests should cover:

- parser accepts numeric literals, quantity literals, symbols, parentheses, unary and binary arithmetic;
- parser accepts only approved functions in approved domains;
- parser rejects imports, attributes, indexing, lambdas, comprehensions, calls to unknown functions, and malformed powers;
- source rendering round-trips to a stable representation;
- unknown symbols reject with domain-specific diagnostics;
- namespace collisions reject;
- unit-compatible expressions pass;
- unit-incompatible addition/subtraction rejects;
- dimensionless-only function arguments are enforced;
- target parameter unit compatibility is enforced;
- evaluation is deterministic;
- divide-by-zero, non-finite results, and function domain errors are clear;
- parse/validation/lowering do not simulate;
- `.modelspec` expression tests remain unchanged;
- existing `.experimentspec` population, residual-error, IOV, summary, metric, and dynamic export tests remain unchanged.

## 13. Risks and Recommendations

Key risks:

- Grammar divergence between `.modelspec` and `.experimentspec`.
- Weak dimensional validation in population expressions if unit handling remains source-string based.
- Delayed runtime failures if symbol namespaces are not validated early.
- Accidental coupling to pandas/DataFrames if dataset expressions arrive too soon.
- Accidental Python AST expansion beyond the current restricted evaluator.
- DSL complexity for domain users.
- Ambiguity between quantity literals and expression syntax.
- Future GUI/workbench editing difficulties if expressions are only opaque strings.

Recommendations:

- Do not add new expression domains yet.
- First replace the existing population expression string evaluator with custom AST infrastructure.
- Keep model equations in `.modelspec`.
- Keep experiment expressions as parameter/data transformations only.
- Require explicit namespaces before dataset or metadata expressions are allowed.
- Treat unit validation as part of the expression contract, not an optional runtime convenience.

## 14. Go/No-Go Recommendation

Go for V0.9.1 phase 2 only if it is limited to inert AST/parser/source-renderer infrastructure and security tests.

No-go for broader expression execution until:

- a custom experiment expression AST exists;
- namespace validation is explicit;
- unit/dimensional checks are designed for the target domain;
- current population expression behavior is migrated without regression;
- no Python `eval`, callables, runtime object access, or model RHS mutation can enter through the new layer.
