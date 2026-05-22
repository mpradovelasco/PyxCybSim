---
mode: agent
tools: ['codebase']
description: Extend an existing PyxCybSim Python module while preserving contracts, units, and architecture.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/module-extend-python.prompt.md`.
- Short reference alias: `/module-extend-python`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/module-extend-python.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.
- Use canonical `tools/agent/` scripts for validation when applicable.


Use this prompt when the user asks to add functionality to an existing Python module or revise it without a full redesign.

## Required process

1. Inspect the existing module, nearest callers, and relevant tests.
2. Identify the architectural layer and the existing contract.
3. State the extension design before editing: new capability, preserved behavior, affected functions/classes, public API impact, unit and dimension assumptions, compatibility risks, and tests.
4. Implement the smallest coherent diff.
5. Add or update tests that fail without the extension and pass with it.
6. Provide exact validation commands.

## Extension constraints

- Preserve existing behavior by default.
- Do not rename public functions/classes unless explicitly requested.
- Do not broaden scope beyond the requested layer.
- Keep backward-compatible defaults.
- Avoid hidden global state.
- Prefer explicit new parameters with conservative defaults over implicit behavior changes.
- If the extension affects serialization, datasets, or exports, document column/schema compatibility.
- If the extension affects simulation, document time-grid, input, state-jump, and unit assumptions.
- If the extension affects metrics, tie the implementation to the mathematical definition or equation used.

## Output format

1. Extension design.
2. Files changed.
3. Compatibility notes.
4. Tests added or updated.
5. Validation commands.
6. Remaining assumptions or deferred work.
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
