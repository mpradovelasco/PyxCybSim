---
description: Workflow prompt for declarative high-level studies.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/flow-study.prompt.md`.
- Short reference alias: `/flow-study`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/flow-study.prompt.md`.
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

Use this workflow when the task should be organized around the declarative Study API or another high-level study abstraction. It may apply to notebooks, examples, tests, or source modules.

Primary reference:
- `Hybrid_studyAPI.ipynb`

Scope:
- Prefer declarative study structure over low-level orchestration.
- Keep the work focused on study definition, execution, and structured result presentation.
- Do not fall back to low-level runner code unless explicitly requested.

When extending incrementally:
1. Inspect any existing model/system/manager cells already present.
2. Add only the study-layer cells needed for the requested extension.
3. Reuse previously defined scientific objects where sensible.
4. Keep the declarative layer explicit and inspectable.

Preferred additions:
- study configuration
- cohort/subject/therapy or case declarations
- execution through the study layer
- structured result summaries
- brief note on what remains declarative versus what belongs in reusable Python code

---

## Validation selection

Choose validation from the artifact and task scope, not from the workflow name alone.

- Python module/source changes: prefer `conda run -n om_env python tools/agent/env_check.py` plus focused `conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <focused-test-path-or-package>`.
- Notebook creation, editing, or repair: use `conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace`; use `inspect_notebook.py` first when diagnosing stale outputs or failures.
- R/PKNCA work: run `conda run -n om_env python tools/agent/preflight_runtime.py r pknca` before R-dependent validation.
- Modelica/FMU work: run `conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu` before FMU/OpenModelica-dependent validation.
- Prompt, guide, or documentation-only changes: static inspection is sufficient unless executable code or notebooks changed.

Report commands attempted, exit status, log paths when available, final status, and any blocker. Do not claim validation success when validation was blocked.
