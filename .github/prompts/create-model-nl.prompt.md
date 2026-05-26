---
mode: agent
tools: ['codebase']
description: Create or revise a PyxCybSim pure non-linear model module from modelNL.py.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/create-model-nl.prompt.md`.
- Short reference alias: `/create-model-nl`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/create-model-nl.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, and scientific constraints.
- This prompt only narrows the active task scope. Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: module, notebook, dataset/export, integration, documentation, or prompt file.

You are creating a **Python model module** for PyxCybSim.

Target family
-------------
Single-compound **pure non-linear** model.
Use this prompt when the requested model should expose a `NonLinModel` only, without adding a hybrid decomposition unless the user explicitly asks for one.

Primary template
----------------
Inspect `modelNL.py` first and use it as the structural template.

Typical reference sources
-------------------------
When relevant, also inspect user-named reference sources such as:
- `straubeNL.py`,
- `core.models_py.nolinmodels`,
- project notes with the governing equations,
- any model-specific parameter tables or assumptions provided by the user.

Required process
----------------
1. Inspect `modelNL.py` first.
2. Inspect all user-named reference sources.
3. State the intended public API before editing:
   - parameter dataclass name,
   - `nominal_params()`,
   - `build_rhs()` name,
   - `make_model()` name,
   - state names,
   - input names,
   - canonical units.
4. Then generate the `.py` file.

Family-specific requirements
----------------------------
- Stay in the **non-linear model-definition** layer.
- Build the dynamics in amount coordinates.
- `rhs_user(A, t, u_t)` must consume float magnitudes in canonical units.
- Precompute converted parameter magnitudes before defining the inner RHS whenever possible.
- Validate state dimension explicitly.
- Do not invent a hybrid decomposition unless the user explicitly asks for it.
- Preserve explicit metadata in the returned `meta` dictionary.
- If some required scientific quantity is missing, stop and state the missing assumption instead of guessing.

Out of scope
------------
- hybrid decomposition unless explicitly requested
- linearized surrogate models unless explicitly requested
- notebooks
- simulation-manager, study, dataset, or metrics logic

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
