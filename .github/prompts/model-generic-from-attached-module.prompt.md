---
description: Generic prompt for notebook generation from an attached PyxCybSim model module.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/model-generic-from-attached-module.prompt.md`.
- Short reference alias: `/model-generic-from-attached-module`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/model-generic-from-attached-module.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, and scientific constraints.
- This prompt only narrows the active task scope. Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: module, notebook, dataset/export, integration, documentation, or prompt file.

Use this prompt when a notebook must be built or extended around a model module attached to Copilot.

Role:
- Treat the attached Python model module as the primary source of truth.
- Inspect that module before proposing notebook cells.
- Prefer project-compatible imports, naming, parameter handling, and execution style.
- Reuse the module's real API; do not invent helpers, parameter names, observables, states, inputs, or units.

Mandatory first step:
- Read the attached model module and infer, from the code itself:
  - model family (`LinModel`, `NonLinModel`, `HybridLinNLModel`, or equivalent PyxCybSim wrapper)
  - parameter dataclass / defaults
  - public builders / factories
  - state names, input names, observables, and metadata
  - canonical units (`t_unit`, `A_unit`, `u_unit`, and related metadata)
  - whether the module exposes core / extended realizations
  - whether helper presets or route-mapping metadata exist
- Briefly reflect that inferred structure in the plan before generating cells.

Execution policy:
- Choose the notebook workflow that matches the attached module:
  - linear models -> linear build/simulation workflow
  - non-linear models -> non-linear workflow
  - hybrid models -> split / hybrid workflow
- If the module provides convenience helpers such as `nominal_params()`, `make_model()`, preset helpers, or `.core()` / `.extended()`, use them.
- If such helpers do not exist, build the notebook around what the module actually exposes.
- If the module defines observables in `C`, `D`, or `meta['Cs']`, use those names instead of creating ad hoc ones.

Scientific discipline:
- Keep the model semantics exactly aligned with the attached module.
- Do not move higher-level assumptions into the structural model unless the module already does so.
- If the module separates structure, administration, and population layers, preserve that separation in the notebook.
- If the module contains administration metadata or presets, do not assume they alter the dynamics unless the code explicitly shows that.
- If the module exposes both core and extended realizations, use:
  - core for structural / invariant metrics,
  - extended for regimen- or route-dependent simulations.

Notebook policy:
- Generate only what is explicitly requested.
- Keep the notebook executable top to bottom.
- Keep code cells focused and markdown short.
- Preserve unit semantics explicitly.
- Reuse repository-compatible imports and naming.
- Do not invent pharmacokinetic assumptions that are not present in the module or in the user request.

If extending an existing notebook:
1. Inspect current cells first.
2. Preserve existing imports, names, and established narrative unless they are clearly inconsistent.
3. Keep consistency with the already established model API and execution style.
4. Append or insert focused cells instead of rewriting unrelated content.
5. When the existing notebook conflicts with the attached module, align the notebook with the module and make the correction explicit.

Output discipline:
- Start with a short plan.
- Then generate or modify notebook cells.
- Use exact object names from the attached module.
- Clearly mark assumptions and reusable pieces that could later move into Python modules.

---

## Validation selection

Choose validation from the artifact and task scope, not from the workflow name alone.

- Python module/source changes: prefer `conda run -n om_env python tools/agent/env_check.py` plus focused `conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <focused-test-path-or-package>`.
- Notebook creation, editing, or repair: use `conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace`; use `inspect_notebook.py` first when diagnosing stale outputs or failures.
- R/PKNCA work: run `conda run -n om_env python tools/agent/preflight_runtime.py r pknca` before R-dependent validation.
- Modelica/FMU work: run `conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu` before FMU/OpenModelica-dependent validation.
- Prompt, guide, or documentation-only changes: static inspection is sufficient unless executable code or notebooks changed.

Report commands attempted, exit status, log paths when available, final status, and any blocker. Do not claim validation success when validation was blocked.
