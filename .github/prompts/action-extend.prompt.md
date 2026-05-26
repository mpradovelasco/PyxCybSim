---
description: Action prompt for extending an existing module, notebook, study, or documentation artifact without breaking its structure.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/action-extend.prompt.md`.
- Short reference alias: `/action-extend`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/action-extend.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, and scientific constraints.
- This prompt only narrows the active task scope. Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: module, notebook, dataset/export, integration, documentation, or prompt file.

## Artifact pairing

This action prompt is not sufficient alone. Pair it with the artifact prompt that owns validation and implementation semantics:

- modules: `module-create-python.prompt.md`, `module-extend-python.prompt.md`, or `module-review-python.prompt.md`;
- notebooks: `notebook-model-evaluation-from-module.prompt.md`, `notebook-baseline-evaluation-from-module.prompt.md`, `review-failing-nb.prompt.md`, or `review-domain-nb.prompt.md`;
- layer-specific work: one `flow-*` prompt if a PyxCybSim architectural layer must be constrained.

Use this action prompt when the user wants to add a bounded capability, analysis, API, section, or validation path to an existing artifact while preserving its current structure and contracts. Pair it with `module-extend-python.prompt.md` for modules or a notebook prompt for notebooks.

Action rules:
- Inspect the current artifact first.
- Preserve existing imports, public APIs, variables, helper functions, notebook state, and narrative unless clearly inconsistent.
- Add targeted code, cells, or text instead of broad rewrites.
- Respect the active module/notebook/workflow prompt and overlays.

When applied:
1. Identify insertion points.
2. Add only the cells needed for the requested extension.
3. Keep the notebook executable top to bottom after the change.
4. Flag duplicated logic or narrative that could later move to a better layer, but do not refactor it unless asked.

---

## Validation selection

Choose validation from the artifact and task scope, not from the workflow name alone.

- Python module/source changes: prefer `conda run -n om_env python tools/agent/env_check.py` plus focused `conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <focused-test-path-or-package>`.
- Notebook creation, editing, or repair: use `conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace`; use `inspect_notebook.py` first when diagnosing stale outputs or failures.
- R/PKNCA work: run `conda run -n om_env python tools/agent/preflight_runtime.py r pknca` before R-dependent validation.
- Modelica/FMU work: run `conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu` before FMU/OpenModelica-dependent validation.
- Prompt, guide, or documentation-only changes: static inspection is sufficient unless executable code or notebooks changed.

Report commands attempted, exit status, log paths when available, final status, and any blocker. Do not claim validation success when validation was blocked.
