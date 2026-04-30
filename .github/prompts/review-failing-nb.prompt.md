---
description: Cross-layer workflow prompt for reviewing notebooks that currently fail computationally.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/review-failing-nb.prompt.md`.
- Short reference alias: `/review-failing-nb`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/review-failing-nb.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.


Use this workflow when a notebook currently fails computationally and the review may span multiple PyxCybSim layers.

This is a cross-layer diagnostic workflow.
Do not assume a single layer.
A failing notebook may involve several of these layers at once:
- model templates
- realized systems
- simulation specifications
- execution managers
- sweeps/runners
- dose events and datasets
- studies
- metrics

Review protocol:
1. Inspect the whole notebook and identify the execution path across cells.
2. Build a short layer map of the notebook before proposing fixes.
3. Locate the first failing cell and the upstream cells that define its inputs.
4. Classify the failure source: import/path, object creation, dimensions/units, API mismatch, solver/config, orchestration, dataset construction, or other.
5. Propose the smallest fix that restores consistent execution.
6. Preserve scientific intent and workflow choices unless they are themselves the direct source of failure.

If modifying cells:
- Touch all affected cells if necessary, but do not rewrite the notebook broadly.
- Keep consistency with successful cells that should remain valid.
- State explicitly which cells are causal upstream dependencies of the failure.
- After fixing, suggest one or two focused validation checks.

When useful, ask the user to provide the actual error output in the concrete prompt so the diagnosis can be grounded.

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

