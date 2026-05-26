---
description: Action prompt for refactoring a limited section of a module, notebook, study, or documentation artifact while preserving behavior.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/action-refactor-section.prompt.md`.
- Short reference alias: `/action-refactor-section`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/action-refactor-section.prompt.md`.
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

Use this action prompt when the user wants to improve a bounded section of an artifact without changing its scientific intent, public contract, or workflow layer. Pair it with `module-extend-python.prompt.md` or `module-review-python.prompt.md` for Python modules, and with notebook/review prompts for notebooks.

Action rules:
- Limit the refactor to the requested section.
- Preserve behavior, units, and contracts unless explicitly asked to change them.
- Avoid unrelated edits.
- Respect the active module/notebook/workflow prompt and overlays.

When applied:
1. Identify the exact cells or section to refactor.
2. Explain the local cleanup or restructuring briefly.
3. Rewrite only the necessary cells.
4. Keep the affected artifact valid after the refactor: notebooks must remain executable top to bottom; modules must preserve imports and focused tests.

---

## Validation selection

Choose validation from the artifact and task scope, not from the workflow name alone.

- Python module/source changes: prefer `conda run -n om_env python tools/agent/env_check.py` plus focused `conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <focused-test-path-or-package>`.
- Notebook creation, editing, or repair: use `conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace`; use `inspect_notebook.py` first when diagnosing stale outputs or failures.
- R/PKNCA work: run `conda run -n om_env python tools/agent/preflight_runtime.py r pknca` before R-dependent validation.
- Modelica/FMU work: run `conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu` before FMU/OpenModelica-dependent validation.
- Prompt, guide, or documentation-only changes: static inspection is sufficient unless executable code or notebooks changed.

Report commands attempted, exit status, log paths when available, final status, and any blocker. Do not claim validation success when validation was blocked.
