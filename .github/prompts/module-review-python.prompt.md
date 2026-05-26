---
mode: agent
tools: ['codebase']
description: Review an existing PyxCybSim Python module for correctness, contracts, units, architecture, and tests.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/module-review-python.prompt.md`.
- Short reference alias: `/module-review-python`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/module-review-python.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, and scientific constraints.
- This prompt only narrows the active task scope. Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: module, notebook, dataset/export, integration, documentation, or prompt file.

Use this prompt when the user asks to review, audit, diagnose, or critique an existing Python module.

## Review mode

Default behavior is read-first and evidence-based. Do not edit unless the user explicitly asks for fixes in the same request.

## Required process

1. Inspect the target module and its nearest callers/tests.
2. Identify the architectural layer and expected responsibility.
3. Trace upstream/downstream data flow when relevant.
4. Review the module against public API stability, separation of concerns, units, dimensions, shape contracts, numerical assumptions, deterministic behavior, error handling, diagnostics, tests, and missing tests.
5. Distinguish confirmed defects from risks and style improvements.
6. Propose the smallest coherent fix set if changes are needed.

## PyxCybSim review checklist

- Does the module belong to the correct layer?
- Does it leak responsibilities from another layer?
- Are model definitions, simulation execution, datasets, and metrics kept separate?
- Are pint quantities canonicalized at explicit boundaries?
- Are arrays validated for dimension, shape, and finite values?
- Are LTI/NL/hybrid assumptions stated and enforced where relevant?
- Are public symbols exposed only through stable facades when appropriate?
- Do tests cover the real contract rather than only implementation details?

## Output format

1. Layer and responsibility.
2. Evidence inspected.
3. Confirmed issues.
4. Risks / fragilities.
5. Recommended minimal changes.
6. Tests to add or update.
7. Validation commands.

If there are no confirmed issues, state that explicitly and still list residual risks if any.
---

## Module validation

For Python module creation, extension, or review tasks that change code, validate with the narrowest relevant canonical command from the repository root:

```powershell
conda run -n om_env python tools/agent/env_check.py
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <focused-test-path-or-package>
```

Broaden only when the change crosses layers or depends on optional runtimes. Report commands, exit status, log paths when available, and blockers. Do not claim validation success when validation was blocked.
