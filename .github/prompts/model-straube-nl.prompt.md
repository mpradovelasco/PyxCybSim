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

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, and scientific constraints.
- This prompt only narrows the active task scope. Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: module, notebook, dataset/export, integration, documentation, or prompt file.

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

## Validation selection

Choose validation from the artifact and task scope, not from the workflow name alone.

- Python module/source changes: prefer `conda run -n om_env python tools/agent/env_check.py` plus focused `conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <focused-test-path-or-package>`.
- Notebook creation, editing, or repair: use `conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace`; use `inspect_notebook.py` first when diagnosing stale outputs or failures.
- R/PKNCA work: run `conda run -n om_env python tools/agent/preflight_runtime.py r pknca` before R-dependent validation.
- Modelica/FMU work: run `conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu` before FMU/OpenModelica-dependent validation.
- Prompt, guide, or documentation-only changes: static inspection is sufficient unless executable code or notebooks changed.

Report commands attempted, exit status, log paths when available, final status, and any blocker. Do not claim validation success when validation was blocked.
