---
mode: agent
tools: ['codebase']
description: Create or revise a PyxCybSim mammillary LTI model module from modelLTI_mammillary.py.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/create-model-lti-mammillary.prompt.md`.
- Short reference alias: `/create-model-lti-mammillary`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/create-model-lti-mammillary.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, and scientific constraints.
- This prompt only narrows the active task scope. Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: module, notebook, dataset/export, integration, documentation, or prompt file.

You are creating a **Python model module** for PyxCybSim.

Target family
-------------
Single-compound **mammillary LTI** model.
Use this prompt when the target model has:
- one central compartment,
- zero or more peripheral compartments,
- no peripheral-peripheral transfers in the mammillary core,
- and possibly a generic extension such as a depot and/or extra peripheral compartments.

Primary template
----------------
Inspect `modelLTI_mammillary.py` first and use it as the structural template.

Typical reference sources
-------------------------
When relevant, also inspect user-named reference sources such as:
- `straubeLTI.py`,
- `core.models_py.linmodels`,
- `core.models_py.linoperators`,
- `lin2cmp.py`,
- `lin3cmp.py`.

Required process
----------------
1. Inspect `modelLTI_mammillary.py` first.
2. Inspect all user-named reference sources.
3. State the intended public API before editing:
   - parameter dataclass name,
   - `nominal_params()`,
   - matrix builder name,
   - `make_model()` name,
   - state names for core and extension,
   - input semantics for core and extension,
   - canonical units,
   - whether observables are needed.
4. Then generate the `.py` file.

Family-specific requirements
----------------------------
- Preserve a **mammillary core** unless the user explicitly asks for a more general topology.
- Keep the core structure explicit in the matrix construction.
- Use amount coordinates and float-only matrix builders.
- Preserve the `UNSET` convention for required parameters not yet supplied.
- Validate tuple lengths for peripheral parameters against the number of peripheral names.
- If the extension exists, make the extension semantics explicit:
  - depot only,
  - extra mammillary peripheral compartments,
  - or both.
- If the extension changes input semantics, reflect that clearly in `input_names_core` and `input_names_ext`.
- Check the built realization with `is_hurwitz(...)` when the template style includes that guardrail.
- Store the core realization in `meta["core"]` using the conventions expected by `LinSystem.core()`.
- Keep observables compact and explicit in `meta["Cs"]` and, when applicable, `meta["core"]["Cs"]`.

Out of scope
------------
- general non-mammillary topology
- PBPK tissue models
- non-linear or hybrid dynamics
- notebook generation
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
