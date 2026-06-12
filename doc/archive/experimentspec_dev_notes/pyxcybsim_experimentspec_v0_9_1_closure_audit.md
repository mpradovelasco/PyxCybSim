# V0.9.1 Closure Audit — Safe Population Algebraic Expressions

## 1. Final V0.9.1 capabilities

V0.9.1 adds a safe algebraic expression infrastructure for `.experimentspec` and integrates evaluation only into the already existing population parameter expression context.

Final supported scope:

- immutable experiment-expression AST;
- deterministic source renderer;
- symbol discovery;
- pure scalar interpreter over the custom AST;
- population parameter expression evaluation;
- target-parameter unit compatibility validation after population expression evaluation.

No other `.experimentspec` domain evaluates expressions in V0.9.1.

## 2. Expression parser/AST contract

The expression implementation lives in `core/scenarios/experiment_specs/expressions.py`.

AST nodes:

- `NumberExpr`;
- `QuantityExpr`;
- `SymbolExpr`;
- `UnaryExpr`;
- `BinaryExpr`;
- `CallExpr`.

Supported syntax:

- numeric literals;
- compact quantity literals such as `70 kg` and `1.2 L/h`;
- symbols;
- parentheses;
- unary `+` and `-`;
- binary `+`, `-`, `*`, `/`, `**`;
- population legacy `^` exponent spelling, adapted before expression parsing;
- calls to `exp`, `log`, `sqrt`, `min`, `max`, and `clip`.

The parser rejects comparisons, boolean operators, conditionals, assignment, indexing, attribute access, comprehensions, lambdas, strings, dictionaries, lists, arbitrary function names, semicolons, and multi-statement input.

`expr_to_source` renders deterministic source preserving precedence. `iter_symbols` returns true symbols only; function names and quantity units are not symbols.

## 3. Scalar interpreter contract

`evaluate_scalar_expr(expr, namespace, *, unit_namespace=None)` evaluates only the custom immutable AST. It does not evaluate Python source or Python AST objects.

Supported evaluation:

- `NumberExpr`;
- `QuantityExpr` through an explicit unit namespace;
- `SymbolExpr` through an explicit scalar namespace;
- unary `+` and `-`;
- binary `+`, `-`, `*`, `/`, `**`;
- `exp`, `log`, `sqrt`, `min`, `max`, `clip`.

The interpreter rejects unknown symbols, division by zero, non-finite results, invalid math domains, unsupported functions, missing quantity units, and incompatible unit operations.

## 4. Population-expression integration

Population parameter expressions now use:

```text
parse_expr(...)
evaluate_scalar_expr(...)
```

The former restricted Python AST evaluator has been removed from population materialization.

Population expression evaluation remains deterministic and does not perturb:

- population RNG;
- residual-error RNG;
- IOV RNG;
- subject ordering;
- metadata conventions.

## 5. Unit/dimensional validation policy

Validation occurs after expression evaluation and before storing each population parameter override.

Target base value policy:

- target parameters are resolved from the nominal model `params`;
- unresolved population parameter targets are rejected;
- no unknown target parameter is silently created.

Override policy:

- unit-bearing expression result + unit-bearing target: require dimensional compatibility and convert to target unit;
- numeric result + unit-bearing target: accept as a magnitude in the target parameter unit;
- unit-bearing non-dimensionless result + numeric/dimensionless target: reject;
- numeric result + numeric target: preserve current behavior.

Function dimensional policy:

- `exp` and `log` require dimensionless arguments;
- `sqrt` currently requires a dimensionless argument;
- `min`, `max`, and `clip` require mutually compatible units when quantities are present;
- exponent values must be dimensionless when unit-bearing.

Full symbolic dimensional algebra remains deferred.

## 6. Security model

V0.9.1 expression handling does not use:

- Python `eval`;
- Python `exec`;
- Python AST execution;
- imports from user expressions;
- user callables;
- attribute access;
- indexing;
- object traversal;
- mutation;
- RNG;
- file, network, process, model, solver, pandas, or runtime objects.

The expression module is intentionally lightweight and independent from simulation, datasets, metrics, solvers, and model builders.

## 7. Static-validation alignment status

The known phase 4 mismatch has been closed.

Before closure, static population expression reference extraction was narrower than the expression parser/evaluator for compact quantity forms. It harvested unit names from expressions such as `1200 mL/h`, causing otherwise valid phase-4 materialization paths to require `validate=False` in focused tests.

Closure hardening aligns parser and validator symbol discovery with the expression parser:

- population `ExpressionDecl.referenced_names` now stores true symbols only;
- quantity unit text is not treated as a population symbol;
- function names are not treated as population symbols;
- legacy `^` population exponent syntax is translated to `**` before expression parsing.

This fix is local to existing population parameter expressions and does not broaden expression support to any new DSL domain.

## 8. Unsupported/deferred expression domains

Still unsupported:

- dataset expressions;
- metric expressions;
- summary expressions;
- residual-error expressions;
- IOV expressions;
- dose transforms;
- export expressions;
- model RHS expressions;
- dotted namespaces;
- conditionals;
- comparisons and logical expressions;
- new functions;
- arbitrary Python or callables.

## 9. Test coverage summary

Coverage includes:

- parser acceptance for the inert expression subset;
- deterministic source rendering;
- symbol discovery;
- interpreter arithmetic and allowed functions;
- unsafe syntax rejection;
- quantity literal evaluation through explicit unit namespace;
- function dimensional restrictions;
- target parameter unit conversion and rejection;
- numeric-as-target-unit population override policy;
- deterministic population materialization and execution regressions;
- parser/model-spec regressions;
- datasets, metrics, dynamic exports, dynamic IOV, LTI IOV, execution, and nonlinear/hybrid regressions.

## 10. Known technical debt

- Full symbolic dimensional algebra is deferred.
- Unit-bearing `sqrt` is deferred; V0.9.1 requires dimensionless `sqrt` input.
- No expression namespace design beyond existing population symbol names.
- No dataset/metric/summary/residual/IOV/dose/export expression integration.

## 11. Recommendation for V0.9.1 closure

V0.9.1 is recommended as closed.

The safe algebraic expression stack is scoped, deterministic, unit-hardened for population parameter expressions, and guarded against arbitrary Python execution.

## 12. Recommended next roadmap step

Recommended next step:

```text
V1.0 — documentation, golden examples, and handoff report
```

No V1.0 implementation is included in V0.9.1 closure.
