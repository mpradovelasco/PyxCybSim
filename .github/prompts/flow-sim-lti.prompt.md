---
description: Workflow prompt for linear experiments using simulation_manager.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/flow-sim-lti.prompt.md`.
- Short reference alias: `/flow-sim-lti`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/flow-sim-lti.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, and scientific constraints.
- This prompt only narrows the active task scope. Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: module, notebook, dataset/export, integration, documentation, or prompt file.

## Artifact scope

This `flow-*` prompt selects the architectural layer and workflow semantics. It does not by itself decide whether the output is a Python module, a notebook, a test, or documentation. Pair it with one of:

- `module-create-python.prompt.md`, `module-extend-python.prompt.md`, or `module-review-python.prompt.md` for Python modules.
- `notebook-model-evaluation-from-module.prompt.md`, `notebook-baseline-evaluation-from-module.prompt.md`, `review-failing-nb.prompt.md`, or `review-domain-nb.prompt.md` for notebooks.
- `action-start.prompt.md`, `action-extend.prompt.md`, or `action-refactor-section.prompt.md` only as an action modifier, not as a substitute for the artifact prompt.

Use this workflow when the task should be organized around the PyxCybSim linear simulation manager layer. It may apply to notebook cells, examples, tests, or source modules.

Primary reference:
- `SimulationManager_LinModel.ipynb`

Scope:
- Prefer SimSpec-like setup, manager-driven execution, and manager-compatible result inspection.
- Keep the work in the `simulation_manager` layer unless the user explicitly asks to switch to sweeps, datasets, or declarative studies.
- Reuse existing model/system objects if already present in earlier cells.

When extending an artifact incrementally:
1. Inspect prior cells and detect existing model/system objects.
2. Add cells that wrap or extend the existing workflow through simulation_manager.
3. Avoid redoing low-level model construction if it already exists.
4. Preserve execution order and top-to-bottom consistency.

Preferred additions:
- simulation specification
- manager invocation
- scenario variations
- compact comparison outputs
- short notes about possible migration to sweeps or studies later

---

## Validation selection

Choose validation from the artifact and task scope, not from the workflow name alone.

- Python module/source changes: prefer `conda run -n om_env python tools/agent/env_check.py` plus focused `conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <focused-test-path-or-package>`.
- Notebook creation, editing, or repair: use `conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace`; use `inspect_notebook.py` first when diagnosing stale outputs or failures.
- R/PKNCA work: run `conda run -n om_env python tools/agent/preflight_runtime.py r pknca` before R-dependent validation.
- Modelica/FMU work: run `conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu` before FMU/OpenModelica-dependent validation.
- Prompt, guide, or documentation-only changes: static inspection is sufficient unless executable code or notebooks changed.

Report commands attempted, exit status, log paths when available, final status, and any blocker. Do not claim validation success when validation was blocked.
