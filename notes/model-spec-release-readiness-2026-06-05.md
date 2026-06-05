# Declarative LINEAR Model-Spec Layer: Release Readiness

Date: 2026-06-05  
Scope: `core/models_py/specs/`, its focused tests, and immediate runtime-model integration  
Decision: **Ready for controlled internal use; not yet ready to advertise as a complete end-to-end model-authoring workflow.**

## Executive Summary

The declarative LINEAR v0.1 layer has a clear architecture and strong focused test coverage.
Its parser/IR, dimensional validator, numeric lowering, and Python code-generation stages preserve
the intended model-definition boundaries. The focused suite passes all 68 tests, and the broad
sandbox suite passes all 263 selected tests with no detected regression.

The remaining release risks are integration gaps rather than failing core behavior:

1. Declared observables are parsed and dimensionally validated, but generated runtime models do not
   include the `C`/`Cs` mappings needed to evaluate them.
2. The persisted reference file `core/models_py/model_specs/two_comp_depot.modelspec` is not exercised
   directly by tests, so it can drift from the tested embedded fixtures.
3. The workflow is discoverable primarily through an agent prompt; there is no user-facing CLI or
   concise public guide that validates or generates from a persisted `.modelspec` file.

## Readiness Status

| Area | Status | Evidence |
|---|---|---|
| Import origin and environment | Pass | `core` resolves to this checkout; canonical environment check reports zero required failures |
| Parser and immutable IR | Pass | Error handling, source context, ordering, frozen dataclasses, and lightweight-import contracts tested |
| Dimensional validation | Pass | Canonical units, K/B dimensions, observables, and contextual validation errors tested |
| Numeric lowering | Pass | Matrix convention, ordering, canonicalization, boundaries, and numeric values tested |
| Python code generation | Pass with scope gap | Deterministic generation, import, parameterization, overwrite protection, and runtime model construction tested |
| Cross-project sandbox regression | Pass | 263 passed, 1 skipped, 8 deselected; three unrelated pytest return-value warnings |
| Persisted-spec workflow | Needs work | Reference `.modelspec` is not directly parsed/validated/generated in tests |
| Runtime observables | Needs decision | Observable names/units are emitted, but no evaluable `C`/`Cs` representation is generated |

## Architecture Review

The implementation respects the intended model-definition pipeline:

```text
.modelspec text
  -> parser and immutable IR
  -> dimensional validator
  -> numeric lowering
  -> optional generated Python LinModel module
```

Boundaries are explicit:

- `core.models_py.specs` stays lightweight and does not import numerical or runtime-model layers.
- Validation owns unit compatibility without constructing numerical matrices.
- Lowering constructs numerical K/B arrays without returning `LinModel` or `LinMatrices`.
- Code generation targets the existing LTI runtime contract without entering scenarios, datasets,
  metrics, or notebooks.
- Tests explicitly protect the `K[destination, origin]` convention and state/input declaration order.

## Release Gaps

### P1: Resolve the runtime-observable contract

The DSL accepts observable expressions and the validator infers their units. Lowering intentionally
leaves `observable_values` empty. Generated modules set `output_names` and `observable_units`, but do
not generate `LinMatrices.C` or `meta["Cs"]`.

This matters because `LinSystem` documents that simulations return states and that observables are
computed afterwards using `C` matrices or `meta["Cs"]`. A generated model therefore carries declared
observable labels without the runtime mapping required to evaluate them.

Recommended decision:

- For LINEAR v0.1, generate `Cs` only for observables that are linear in states, and reject or clearly
  classify unsupported observable expressions.
- Until implemented, document generated observables as validation-only metadata and avoid implying
  that they are runtime outputs.

### P1: Add a persisted reference-spec contract test

Focused tests use embedded spec strings and temporary files. The committed reference artifact
`core/models_py/model_specs/two_comp_depot.modelspec` is not directly exercised.

Add one contract test that:

1. Parses the committed file.
2. Validates and lowers it.
3. Checks the expected nominal K/B matrices and observable units.
4. Generates/imports a module in a temporary directory and builds the model.

This will make the repository example an executable specification instead of documentation that can
drift independently.

### P2: Provide a persisted-file entry point and short user guide

The public convenience code-generation function accepts text, while persisted-file parsing and module
writing must currently be composed by a caller. The detailed workflow exists in
`.github/prompts/create-model-linear-spec.prompt.md`, but normal users need a smaller entry point.

Recommended minimum:

- Add a canonical agent tool or small supported CLI for `validate`, `lower`, and `generate` from a
  `.modelspec` path.
- Add a concise README section showing the source-of-truth workflow and generated-artifact policy.
- Keep package registration and scenario/notebook generation explicitly out of scope.

### P3: Clean unrelated sandbox warnings

The broad sandbox suite passes but reports three `PytestReturnNotNoneWarning` warnings in
`tests/test_sweeps.py`. These do not block the model-spec layer, but converting returned lists into
assertions will keep the project-wide validation signal clean.

## Prioritized Next Actions

| Priority | Action | Acceptance evidence |
|---|---|---|
| P1 | Decide and implement/document the generated-observable contract | Focused tests prove either generated `Cs` behavior or explicit metadata-only behavior |
| P1 | Add an end-to-end test for `two_comp_depot.modelspec` | Committed spec parses, validates, lowers, generates, imports, and builds |
| P2 | Add a persisted-file validation/generation entry point | One canonical command validates and optionally generates from a `.modelspec` path |
| P2 | Add concise user-facing documentation | README explains LINEAR v0.1 scope, workflow, and limitations |
| P3 | Remove sandbox pytest return-value warnings | Broad sandbox suite passes without warnings |

## Validation Evidence

Import-origin check:

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
```

Result: exit code 0; `core` resolves to the current repository checkout.

Canonical environment check:

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
```

Result: exit code 0; `REQUIRED_FAILURES=0`.

Focused declarative-layer validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_model_spec_parser_linear.py tests/test_model_spec_parser_errors.py tests/test_model_spec_validator_units.py tests/test_model_spec_validator_contract.py tests/test_model_spec_lowering.py tests/test_model_spec_lowering_contract.py tests/test_model_spec_pipeline_contract.py tests/test_model_spec_codegen.py tests/test_model_spec_codegen_contract.py
```

Result: exit code 0; 68 passed.  
Log: `notes/agent-runs/2026-06-05/pytest_sandbox_tests_test_model_spec_parser_linear.py_tests_test_model_spec_parser_errors.py_tests_test_model__120449.log`

Broad sandbox validation:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
```

Result: exit code 0; 263 passed, 1 skipped, 8 deselected, 3 warnings.  
Log: `notes/agent-runs/2026-06-05/pytest_sandbox_all_testpaths_120642.log`

## Deferred Scope

No external-runtime scopes were run. R/PKNCA, Modelica/FMU, LLM, notebook execution, datasets, and
metrics are outside this review because the declarative model-spec layer is currently pure Python and
its immediate generated-model boundary is covered by sandbox tests.
