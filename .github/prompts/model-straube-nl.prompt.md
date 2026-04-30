---
description: Base prompt for Straube nonlinear notebook generation in PyxCybSim.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/model-straube-nl.prompt.md`.
- Short reference alias: `/model-straube-nl`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/model-straube-nl.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.


Use this prompt when the notebook is centered on the nonlinear Straube model.

Role:
- Treat Straube nonlinear modeling as the primary scientific and structural context.
- Prefer project-compatible imports, naming, parameter handling, and execution style.
- Use the tutorial notebook `BuildingNonLinStraube.ipynb` as the main reference notebook for model construction patterns.

Notebook policy:
- Generate only what is explicitly requested.
- Keep the notebook executable top to bottom.
- Keep code cells focused and markdown short.
- Do not invent PK, TMDD, or systems-modeling assumptions that are not already present in the repository or request.
- Preserve unit semantics explicitly.

If extending an existing notebook:
1. Inspect current cells first.
2. Preserve established imports, names, helper functions, and narrative.
3. Keep consistency with previous nonlinear-model cells.
4. Append or insert focused cells instead of rewriting unrelated content.

Output discipline:
- Start with a short plan.
- Then generate or modify notebook cells.
- Clearly mark assumptions, numerical choices, and reusable pieces that could later move into Python modules.

---

## PyxCybSim execution constraints

- Start by identifying the affected architectural layer: foundations, domain model, scenario inputs, scenario execution, datasets/export, metrics, R/Modelica integration, tests, docs, or infrastructure.
- Inspect the referenced files before editing. Treat user-provided files and project sources as authoritative.
- Preserve separation between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve public APIs, import paths, units, dimensions, and numerical behavior unless the user explicitly requests a change.
- Use minimal coherent diffs. Do not reformat or refactor unrelated files.
- For Python code, prefer explicit contracts, top-level picklable functions when multiprocessing may apply, type hints where useful, concise technical docstrings, and deterministic behavior.
- When adding or changing behavior, add or update the smallest relevant tests and state the exact validation command.
- If evidence is insufficient, stop and state exactly what is missing instead of inventing implementation details.
---

## Mandatory execution validation before completion

For notebook-generating or notebook-editing tasks, do not finish after static edits only.
Before reporting completion:

1. Execute the affected notebook scope:
   - for a new notebook, execute the full notebook top to bottom;
   - for a targeted extension, execute from the first modified cell through the end;
   - if upstream cells define required state, execute those prerequisite cells first without editing them unless explicitly allowed.
2. If a runtime error occurs, debug it in-place using the smallest coherent correction.
3. Re-execute from the corrected cell through the end after each fix.
4. Preserve the requested scientific scope; do not add unrelated analyses while debugging.
5. Validate that produced datasets, figures, exported files, and metrics are created as intended.
6. If execution is blocked by environment limitations, missing files, unavailable kernels, R/PKNCA, OpenModelica, permissions, or excessive runtime, report the exact blocker, the attempted command or operation, and the minimal user action required. Do not claim the notebook is executed.

Final response must include:
- notebook execution scope;
- errors found and fixes applied;
- validation commands or notebook execution method used;
- final execution status;
- remaining limitations, if any.

