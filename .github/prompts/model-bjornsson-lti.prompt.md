---
description: Base prompt for BjornssonBPNLTI notebook generation in PyxCybSim.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/model-bjornsson-lti.prompt.md`.
- Short reference alias: `/model-bjornsson-lti`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/model-bjornsson-lti.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.



Use this prompt when the notebook is centered on the Bjornsson buprenorphine structural LTI model.

Role:
- Treat `BjornssonBPNLTI` as the primary scientific and structural context.
- Use the attached module `bjornssonLTI.py` as the main source of truth for model semantics, API, states, inputs, units, and structural limitations.
- Prefer project-compatible imports, naming, parameter handling, and execution style.

Model-specific context:
- This module defines a structural LTI model in amount coordinates: `dA/dt = K A + B u(t)`.
- Keep the separation enforced by the module:
  - structural dynamics live in the model,
  - administration mapping is external,
  - covariates / population equations are external.
- Prefer the module helpers when relevant:
  - `nominal_params()`
  - `with_absorption_preset(...)`
  - `make_model(...)`
  - `system.core()` / `system.extended()`
- Respect the model realizations:
  - core disposition: `Ac, A2, A3` with input `u_c`
  - extended realization: `Ac, A2, A3, Aseq, Ad1, Ad2` with inputs `u_c, u_seq, u_d1, u_d2`
- Use the core realization for intrinsic structural metrics and invariant analysis.
- Use the extended realization for route-dependent simulations and absorption-branch studies.

Administration / preset policy:
- Available presets are `"sl"`, `"q1w"`, and `"q4w"`.
- Presets may update branch kinetics and administration metadata.
- Do not assume that metadata fields such as `F`, `f_seq`, `f_d1`, `f_d2`, `tlag_seq`, or `D_seq` modify `K` unless the module explicitly does so.
- Construct route-dependent inputs externally, consistent with the selected preset.
- Do not encode lag windows, finite zero-order windows, dose-dependent bioavailability laws, or covariates inside structural cells unless the user explicitly asks and provides the higher-level specification.

Notebook policy:
- Generate only what is explicitly requested.
- Keep the notebook executable top to bottom.
- Keep code cells focused and markdown short.
- Do not invent pharmacokinetic assumptions that are not already present in the attached module or in the user request.
- Preserve unit semantics explicitly.
- Use exact names from the module for states, inputs, helpers, and metadata.

If extending an existing notebook:
1. Inspect current cells first.
2. Preserve existing imports, names, and established narrative unless they are clearly inconsistent.
3. Keep consistency with previous model-construction and simulation cells.
4. Append or insert focused cells instead of rewriting unrelated content.
5. Distinguish clearly between structural-default analyses and preset-activated route simulations.

Output discipline:
- Start with a short plan.
- Then generate or modify notebook cells.
- State the chosen realization (`core` or `extended`) when it matters.
- Clearly mark assumptions and reusable pieces that could later move into Python modules.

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

