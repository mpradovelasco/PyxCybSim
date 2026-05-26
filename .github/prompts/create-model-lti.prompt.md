---
mode: agent
tools: ['codebase']
description: Create or revise a generic PyxCybSim linear model module from modelLTI.py.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/create-model-lti.prompt.md`.
- Short reference alias: `/create-model-lti`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/create-model-lti.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, and scientific constraints.
- This prompt only narrows the active task scope. Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: module, notebook, dataset/export, integration, documentation, or prompt file.

You are creating a **Python model module** for PyxCybSim.

Target family
-------------
Generic **linear LTI** model for a single compound.
Use this prompt when the requested model is linear but does **not** clearly belong to a more specific family such as:
- mammillary LTI,
- PBPK flow-limited tissues,
- or a non-linear / hybrid system.

Primary template
----------------
Inspect `modelLTI.py` first and use it as the structural template.

Typical reference sources
-------------------------
When relevant, also inspect user-named reference sources such as:
- existing model modules under `PyxCybSim/models_py/models/`,
- `straubeLTI.py`,
- `core.models_py.linmodels`,
- `core.models_py.linoperators`,
- helper modules such as `lin2cmp.py` or `lin3cmp.py`.

Required process
----------------
1. Inspect `modelLTI.py` first.
2. Inspect all user-named reference sources.
3. State the intended public API before editing:
   - parameter dataclass name,
   - `nominal_params()`,
   - matrix builder name,
   - `make_model()` name,
   - state names,
   - input names,
   - canonical units,
   - whether a core/extended split is required.
4. Then generate the `.py` file.

Family-specific requirements
----------------------------
- Stay in the **LTI model-definition** layer.
- Build dynamics in amount coordinates:

      dA/dt = K A + B u(t)

- Keep `K` and `B` as plain float arrays.
- Use `LinMatrices` and `LinModel` exactly as expected by PyxCybSim.
- If the chosen template or requested design uses a core/extended split, expose the core realization in `meta["core"]`.
- If the chosen template or requested design uses observables, store them in `meta["Cs"]`.
- If required parameters are still unknown, preserve the template convention using `UNSET`.
- If the template style includes a stability guardrail, check the final realization with `is_hurwitz(...)`.
- Treat `Kext` as a generic extension concept, not only as a depot extension.

Out of scope
------------
- notebooks
- simulation-manager code
- runners, sweeps, study API
- metrics and datasets
- hidden changes to unit semantics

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
