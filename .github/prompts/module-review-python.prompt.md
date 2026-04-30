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

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.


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

## Mandatory execution validation before completion

For Python module creation, extension, or review tasks that change code, do not finish after static edits only.
Before reporting completion:

1. Run the narrowest relevant validation first:
   - import/smoke check for the edited module;
   - focused pytest path covering the changed behavior;
   - broader sandbox test subset when the change affects shared contracts.
2. If a test or import fails, debug it in-place using the smallest coherent correction.
3. Re-run the failing validation after each fix, then run the relevant focused validation again.
4. Preserve public APIs, units, dimensions, numerical behavior, and deterministic execution unless the user explicitly requested a change.
5. If validation is blocked by environment limitations, missing dependencies, missing data, permissions, or unavailable services, report the exact blocker, the attempted command, and the minimal user action required. Do not claim the code is validated.

Preferred command pattern from the repository root:

```powershell
conda run -n om_env python -c "import sys; print(sys.executable)"
conda run -n om_env python -m pytest <focused-test-path> -vv -s --tb=short -x --basetemp=.pytest_tmp
```

Final response must include:
- files changed;
- validation commands run;
- errors found and fixes applied;
- final validation status;
- remaining limitations, if any.

