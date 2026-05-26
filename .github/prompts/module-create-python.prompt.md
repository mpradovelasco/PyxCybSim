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

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, and scientific constraints.
- This prompt only narrows the active task scope. Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: module, notebook, dataset/export, integration, documentation, or prompt file.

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

## Module validation

For Python module creation, extension, or review tasks that change code, validate with the narrowest relevant canonical command from the repository root:

```powershell
conda run -n om_env python tools/agent/env_check.py
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <focused-test-path-or-package>
```

Broaden only when the change crosses layers or depends on optional runtimes. Report commands, exit status, log paths when available, and blockers. Do not claim validation success when validation was blocked.
