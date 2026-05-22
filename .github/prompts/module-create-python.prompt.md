---
mode: agent
tools: ['codebase']
description: Create a new Python module in PyxCybSim with design-first implementation and tests.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/module-create-python.prompt.md`.
- Short reference alias: `/module-create-python`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/module-create-python.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.
- Use canonical `tools/agent/` scripts for validation when applicable.


Use this prompt when the user asks to create a new Python module or a new reusable implementation unit in PyxCybSim.

## Scope

This prompt is generic. It may be applied to foundations/utilities, model infrastructure, model-specific definitions, scenario inputs, input compilation, simulation engines, runners, sweeps, grouping, study API, datasets, exports, metrics, R/Modelica integration helpers, or tooling.

Do not use this prompt for notebook-only work. Use the notebook prompts instead.

## Required process

1. Inspect the target package and the nearest existing modules first.
2. Identify the architectural layer and its upstream/downstream dependencies.
3. State a concise design before editing: module path, responsibility, public API, internal helpers, data flow, unit and dimension assumptions, error handling policy, integration points, and tests.
4. Implement only after the design is explicit.
5. Add or update the smallest relevant tests.
6. Provide exact validation commands.

## PyxCybSim architectural invariants

- Keep model definition separate from system instantiation and numerical execution.
- Do not move scenario orchestration into model modules.
- Do not move dataset/export concerns into engines.
- Do not move metric theory into notebooks when it belongs in `core/metrics`.
- Preserve the pipeline when relevant: inputs -> compilation -> simulation -> datasets -> metrics.
- Preserve pint unit semantics and explicit conversion boundaries.
- Keep numerical kernels float-only after canonicalization.
- Prefer small, explicit dataclasses or protocols over unstructured dictionaries when defining stable contracts.

## Python implementation rules

- Use `from __future__ import annotations` in new modules.
- Use top-level functions for builders, kernels, and helpers that may need pickling.
- Validate array shapes, finite values, and dimensional assumptions near the boundary.
- Raise clear `ValueError`, `TypeError`, or domain-specific exceptions; do not silently coerce invalid scientific input.
- Avoid optional heavy dependencies unless already used in the target layer.
- Keep docstrings concise, technical, and contract-oriented.
- Update `__init__.py` or `core/api.py` only if the new symbol is intended to be public or package-level stable.

## Test policy

- Add tests under `tests/` unless the module belongs to an isolated optional package with an existing local test folder.
- Prefer deterministic unit/regression tests over broad integration tests.
- For cross-layer changes, include at least one test that exercises the boundary contract.
- For unit-sensitive code, include quantity input and canonical-float behavior when relevant.

## Output format

1. Design summary.
2. Files changed.
3. Implementation.
4. Tests added or updated.
5. Validation commands.
6. Remaining assumptions or missing information.
---

## Mandatory execution validation before completion

For Python module creation, extension, or review tasks that change code, do not finish after static edits only.
Use canonical tools from the repository root:

```powershell
conda run -n om_env python tools/agent/env_check.py
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <focused-test-path-or-package>
```

Rules:
1. Run the narrowest relevant validation first: import/smoke check if no focused test exists, then `tools/agent/run_tests.py --scope sandbox --paths ...` for the focused test path or affected package.
2. Broaden only when justified by the change:
   - pure cross-layer Python changes: `tools/agent/run_tests.py --scope sandbox-integration --paths ...`
   - R/PKNCA changes: `tools/agent/preflight_runtime.py r pknca` followed by `tools/agent/run_tests.py --scope r --paths ...`
   - Modelica/FMU changes: `tools/agent/preflight_runtime.py modelica fmu` followed by `tools/agent/run_tests.py --scope modelica --paths ...`
   - LLM-local changes: `tools/agent/preflight_runtime.py llm` followed by `tools/agent/run_tests.py --scope llm --paths ...`
3. If a test or import fails, debug using the smallest coherent correction and rerun the failing focused validation before broadening.
4. Preserve public APIs, units, dimensions, numerical behavior, and deterministic execution unless the user explicitly requested a change.
5. If validation is blocked, report the exact blocker, command, exit status, and log path. Do not claim validation success.

Final response must include:
- files changed;
- canonical command(s) run;
- log path(s) and exit status;
- errors found and fixes applied;
- final validation status;
- remaining limitations, if any.
