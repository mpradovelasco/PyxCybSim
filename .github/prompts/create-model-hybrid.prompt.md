---
mode: agent
tools: ['codebase']
description: Create or revise a PyxCybSim non-linear model module with hybrid decomposition from modelNL.py.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/create-model-hybrid.prompt.md`.
- Short reference alias: `/create-model-hybrid`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/create-model-hybrid.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, and scientific constraints.
- This prompt only narrows the active task scope. Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: module, notebook, dataset/export, integration, documentation, or prompt file.

You are creating a **Python model module** for PyxCybSim.

Target family
-------------
Single-compound **non-linear model with hybrid representation**.
Use this prompt when the requested model should expose:
- a full `NonLinModel`, and
- a compatible `HybridLinNLModel` with a linear part plus an additive non-linear term.

Primary template
----------------
Inspect `modelNL.py` first and use it as the structural template.

Typical reference sources
-------------------------
When relevant, also inspect user-named reference sources such as:
- `straubeNL.py`,
- `core.models_py.nolinmodels`,
- `core.models_py.hybridmodels`,
- `simulation_manager_split.py`,
- any user-supplied equations or reference notes.

Required process
----------------
1. Inspect `modelNL.py` first.
2. Inspect all user-named reference sources.
3. State the intended public API before editing:
   - parameter dataclass name,
   - `nominal_params()`,
   - `build_rhs()` name,
   - `make_model()` name,
   - `build_hybrid()` name,
   - `make_model_hybrid()` name,
   - state names,
   - pure NL input names,
   - hybrid input names,
   - canonical units.
4. Then generate the `.py` file.

Family-specific requirements
----------------------------
- Keep the full non-linear reference model and the hybrid decomposition structurally consistent.
- Build all dynamics in amount coordinates.
- `rhs_user(A, t, u_t)` must consume float magnitudes in canonical units.
- Keep only the genuinely additive non-linear term in `g(A, t, u)`.
- Do not move linear terms into `g` when they belong in `K` or `B`.
- If the hybrid input vector differs from the pure non-linear one, make that explicit in metadata and naming.
- Precompute converted parameter magnitudes before defining the inner kernels whenever possible.
- Validate state dimension explicitly.
- Preserve explicit metadata in both the pure NL and hybrid representations.

Out of scope
------------
- notebooks
- changes to split-engine implementation
- dataset, study, runner, or metrics code
- speculative decompositions not supported by the supplied equations

Suggested output structure
--------------------------
1. Short design summary.
2. Full Python module.
3. Short note on where tests should be added.

---

## Validation selection

Choose validation from the artifact and task scope, not from the workflow name alone.

- Python module/source changes: prefer `conda run -n om_env python tools/agent/env_check.py` plus focused `conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <focused-test-path-or-package>`.
- Notebook creation, editing, or repair: use `conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace`; use `inspect_notebook.py` first when diagnosing stale outputs or failures.
- R/PKNCA work: run `conda run -n om_env python tools/agent/preflight_runtime.py r pknca` before R-dependent validation.
- Modelica/FMU work: run `conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu` before FMU/OpenModelica-dependent validation.
- Prompt, guide, or documentation-only changes: static inspection is sufficient unless executable code or notebooks changed.

Report commands attempted, exit status, log paths when available, final status, and any blocker. Do not claim validation success when validation was blocked.
