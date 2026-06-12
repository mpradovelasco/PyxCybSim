# V1.0 Phase 1B Audit - `.experimentspec` Source Version Policy

## 1. Current version handling

The source-version audit inspected the experiment-spec parser, IR, validator, model-binding, lowering, and execution layers, plus existing experiment-spec tests, checked-in test specifications, and current experiment-spec reports.

Implementation files inspected:

- `core/scenarios/experiment_specs/parser.py`
- `core/scenarios/experiment_specs/ir.py`
- `core/scenarios/experiment_specs/validator.py`
- `core/scenarios/experiment_specs/model_binding.py`
- `core/scenarios/experiment_specs/lowering.py`
- `core/scenarios/experiment_specs/execution.py`

Related contract sources inspected:

- `tests/test_experiment_spec_*.py`
- `experiments/experiment_specs/tests/*.experimentspec`
- `doc/pyxcybsim_experimentspec_*.md`

Before this phase, static validation accepted these source `VERSION` literals:

```text
0.1
0.1.1
0.2
0.3
0.4
```

Version handling is string/set based. No semantic version parser, numeric comparison, migration engine, or runtime dispatch table is used. The parser and validator enforce feature availability through explicit literal sets and exact string checks. The IR stores `spec.version` as source provenance, and execution/lowering primarily consume already-validated declarations.

The pre-existing source-version gates were:

| Feature family | Previous accepted source versions |
|---|---|
| baseline fixed-dose experiment contract | `0.1`, `0.1.1`, `0.2`, `0.3`, `0.4` |
| absolute bolus dose assignment | `0.1.1`, `0.2`, `0.3`, `0.4` |
| covariates and population | `0.2`, `0.3`, `0.4` |
| metrics and `metrics_only` | `0.3`, `0.4` |
| `MODEL.kind`, nonlinear/hybrid declarations, dynamic input/state-jump syntax, residual error, occasions/IOV, summaries, and dynamic model syntax | `0.4` |

Late roadmap features from V0.5 through V0.9.1 were already implemented under source `VERSION: 0.4`. Those roadmap labels were not accepted source literals.

## 2. Roadmap versions versus source versions

The repository uses two related but distinct version concepts:

- Source `VERSION` literals in `.experimentspec` files.
- Roadmap labels in audit reports, closure notes, and implementation milestones.

The audit confirms that V0.5, V0.6, V0.7, V0.8, V0.9, and V0.9.1 are roadmap labels, not source-version literals. Their accepted DSL features were layered onto the `0.4` source grammar.

This distinction matters for V1.0 golden examples. Continuing to use `VERSION: 0.4` would be technically valid but misleading for final tutorial material because the source file would name the earlier dynamic-grammar milestone rather than the final stabilized contract. Introducing `VERSION: 1.0` provides a canonical source literal for the implemented V1.0 contract without requiring migration of historical examples.

## 3. Compatibility risks

The change is low risk because version behavior is local and declarative:

- Existing source versions remain valid.
- Existing feature gates remain explicit.
- No older source version receives any newly implemented feature.
- No parser grammar, IR shape, lowering semantics, execution path, dataset logic, metric logic, residual-error logic, IOV materialization, or population semantics are changed.
- `VERSION: 1.0` passes only the gates that `VERSION: 0.4` already passed, plus earlier cumulative gates that later versions already inherited.

Risks considered:

| Risk | Assessment |
|---|---|
| Breaking old examples using `0.1`, `0.1.1`, `0.2`, `0.3`, or `0.4` | Low. The accepted set is extended, not replaced. |
| Accidentally enabling full-contract features for older versions | Low. Existing gates were preserved and moved into named version sets. |
| Invalidating version-gated tests | Low. Tests for rejected old-version features should continue to reject because the old source literals are unchanged. |
| Confusing roadmap versions with source versions | Reduced. This report makes `1.0` the canonical final source version and keeps V0.5-V0.9.1 as roadmap labels. |
| Misleading users about unsupported semantics | Managed by documenting that `1.0` means the currently implemented V0.9.1-closed contract, not deferred features. |
| Needing migration rules | Not needed. Historical source versions remain supported. |
| Needing documentation updates | Yes. Future V1.0 docs and tutorial/golden examples should use `VERSION: 1.0`. |

## 4. Recommended source-version policy

The accepted source-version policy after this phase is:

```text
Existing accepted source versions remain valid:
  0.1
  0.1.1
  0.2
  0.3
  0.4

New accepted source version:
  1.0
```

`VERSION: 1.0` means:

```text
The final V1.0 source grammar and implemented contract as of the closed V0.9.1 feature set.
```

It is a source-version alias for the current full implemented contract, equivalent to `0.4` for feature gates but clearer for final tutorial and golden examples.

`VERSION: 1.0` does not mean:

- external PKNCA execution;
- NONMEM execution;
- BLQ/censoring;
- noisy metric `value_column` support;
- replicate simulation semantics;
- segmented IOV with state carry-over;
- IOV targets outside model parameters;
- algebraic expression domains outside existing population parameter expressions;
- file export during `run_experiment_spec`.

## 5. Changes made

Minimal source-version support was added in the experiment-spec package:

- `core/scenarios/experiment_specs/parser.py`
  - added named version sets for population, metrics, and full-contract parser gates;
  - allowed `1.0` to pass the same parser gates as `0.4` for full-contract sections.
- `core/scenarios/experiment_specs/validator.py`
  - extended `_SUPPORTED_VERSIONS` with `1.0`;
  - added named version sets for absolute dose assignment, population, metrics, and full-contract gates;
  - allowed `1.0` to pass the same validator gates as `0.4`;
  - preserved old-version rejection for unsupported features.
- `core/scenarios/experiment_specs/model_binding.py`
  - allowed `1.0` to pass existing nonlinear/hybrid model-bound checks that previously required `0.4`.
- `core/scenarios/experiment_specs/lowering.py`
  - allowed `1.0` for absolute dose lowering wherever `0.1.1` and later source versions were already accepted.

No runtime execution logic or scientific semantics were changed.

## 6. Tests added

Focused tests were added or updated to cover the source-version policy:

- `tests/test_experiment_spec_parser.py`
  - parses a representative `VERSION: 1.0` source using final-contract sections: nonlinear kind, dynamic input, dynamic state jumps, dynamic table artifacts, metrics, residual error, occasions/IOV, summaries, population, and safe population expressions.
- `tests/test_experiment_spec_validator.py`
  - confirms all historical accepted versions plus `1.0` validate the baseline contract;
  - validates a representative `VERSION: 1.0` full-contract source;
  - confirms an unsupported future noisy-metric option remains guarded under `VERSION: 1.0`.
- `tests/test_experiment_spec_iov_execution.py`
  - confirms a focused dynamic IOV spec executes with source `VERSION: 1.0` and preserves occasion-as-case materialization behavior.

These tests are intentionally focused. They prove source-version acceptance and representative full-contract compatibility without adding broad runtime semantics.

## 7. Remaining documentation implications

Future V1.0 documentation should distinguish:

- accepted source versions, now including `1.0`;
- roadmap labels, especially V0.5 through V0.9.1;
- currently implemented semantics versus deferred features.

The V1.0 book chapter should avoid repeating implementation internals. It should present `VERSION: 1.0` as the canonical tutorial source version and use a short compatibility note for older source versions.

Existing reports that mention accepted source literals before this phase are historically correct for their time. They do not need to be rewritten, but the final V1.0 chapter and golden-example handoff report should supersede them for current user-facing guidance.

## 8. Recommendation for golden examples

Future golden examples under `experiments/tutorial/` should use:

```text
VERSION: 1.0
```

Exceptions should be explicit backward-compatibility examples that intentionally demonstrate older syntax or version-gated behavior.

The recommended canonical meaning for tutorial examples is:

```text
VERSION: 1.0 = full currently implemented V1.0 `.experimentspec` contract.
```

This makes final examples clearer than continuing to use `VERSION: 0.4` for features that were completed in later roadmap milestones.
