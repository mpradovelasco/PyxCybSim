---
description: Action prompt for creating the first minimal scaffold for a module, notebook, section, or documentation artifact.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/action-start.prompt.md`.
- Short reference alias: `/action-start`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/action-start.prompt.md`.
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

Use this action prompt when the user wants the first minimal scaffold for an artifact: a Python module, a notebook, a notebook section, a documentation section, or an operational prompt. Pair it with the appropriate artifact prompt, such as `module-create-python.prompt.md` for modules or `notebook-model-evaluation-from-module.prompt.md` for notebooks.

Action rules:
- Work incrementally.
- Do not overbuild the artifact.
- Prefer a minimal but executable or directly usable skeleton that can be extended later.
- Respect the active module/notebook/workflow prompt and any overlay already chosen.

When applied:
1. Create the smallest useful top-to-bottom executable starting point.
2. Include only essential markdown.
3. Keep cell roles explicit.
4. Mention the next natural extension points.

---

## Validation selection

Choose validation from the artifact and task scope, not from the workflow name alone.

- Python module/source changes: prefer `conda run -n om_env python tools/agent/env_check.py` plus focused `conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <focused-test-path-or-package>`.
- Notebook creation, editing, or repair: use `conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace`; use `inspect_notebook.py` first when diagnosing stale outputs or failures.
- R/PKNCA work: run `conda run -n om_env python tools/agent/preflight_runtime.py r pknca` before R-dependent validation.
- Modelica/FMU work: run `conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu` before FMU/OpenModelica-dependent validation.
- Prompt, guide, or documentation-only changes: static inspection is sufficient unless executable code or notebooks changed.

Report commands attempted, exit status, log paths when available, final status, and any blocker. Do not claim validation success when validation was blocked.
