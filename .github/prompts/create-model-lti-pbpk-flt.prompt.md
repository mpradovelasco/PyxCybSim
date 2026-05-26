---
mode: agent
tools: ['codebase']
description: Create or revise a PyxCybSim single-compound PBPK LTI FLT model from modelLTI_pbpk_flt.py.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/create-model-lti-pbpk-flt.prompt.md`.
- Short reference alias: `/create-model-lti-pbpk-flt`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/create-model-lti-pbpk-flt.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, and scientific constraints.
- This prompt only narrows the active task scope. Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: module, notebook, dataset/export, integration, documentation, or prompt file.

You are creating a **Python model module** for PyxCybSim.

Target family
-------------
Single-compound **PBPK LTI** model with **flow-limited tissues (FLT)**.
Use this prompt when the target model should be linear in amount coordinates and parameterized by tissue physiology.

Primary template
----------------
Inspect `modelLTI_pbpk_flt.py` first and use it as the structural template.

Typical reference sources
-------------------------
When relevant, also inspect user-named reference sources such as:
- PBPK or tissue-based model files under `PyxCybSim/models_py/models/`,
- `core.models_py.linmodels`,
- `core.models_py.linoperators`,
- any project notes or equations explicitly attached by the user.

Default physiological parameterization expected by this family
--------------------------------------------------------------
For each flow-limited tissue, prefer the following explicit parameters when available:
- tissue volume `V_tissue[i]`,
- perfusion flow `Q_tissue[i]`,
- free fraction `fu` or family-specific free-fraction convention,
- tissue/venous partition coefficient `Kp_tissue_to_venous[i]`,
- intrinsic clearance `CLint_tissue[i]`.

Required process
----------------
1. Inspect `modelLTI_pbpk_flt.py` first.
2. Inspect all user-named reference sources.
3. State the intended public API before editing:
   - parameter dataclass name,
   - `nominal_params()`,
   - matrix builder name,
   - `make_model()` name,
   - core and extension state names,
   - core and extension input names,
   - canonical units,
   - whether depot and/or extra tissues are needed.
4. Then generate the `.py` file.

Family-specific requirements
----------------------------
- Keep the PBPK derivation visible in amount coordinates.
- Make the venous/central state and all tissue states explicit.
- Keep tissue arrays aligned by index and validate lengths carefully.
- Preserve the `UNSET` convention for required physiological parameters not yet supplied.
- Treat `n` as determined by tuple lengths; do not hard-code a fixed number of tissues unless the user explicitly requests it.
- If the extension exists, treat it generically:
  - extra FLT tissues,
  - depot,
  - or both.
- Make the meaning of `fu`, `Kp`, perfusion, and `CLint` explicit in the code and docstrings.
- Check the built realization with `is_hurwitz(...)` when the template style includes that guardrail.
- Store the core realization in `meta["core"]`.
- Keep observables and tissue names explicit in metadata.

Out of scope
------------
- permeability-limited or nonlinear PBPK unless the user explicitly requests it
- multi-compound or binding-mediated systems unless explicitly requested
- notebooks
- simulation-manager, dataset, study, or metrics logic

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
