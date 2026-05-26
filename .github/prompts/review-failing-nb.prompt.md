---
description: Cross-layer workflow prompt for reviewing notebooks that currently fail computationally.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/review-failing-nb.prompt.md`.
- Short reference alias: `/review-failing-nb`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/review-failing-nb.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, and scientific constraints.
- This prompt only narrows the active task scope. Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: module, notebook, dataset/export, integration, documentation, or prompt file.

Use this workflow when a notebook currently fails computationally and the review may span multiple PyxCybSim layers.

This is a cross-layer diagnostic workflow.
Do not assume a single layer.
A failing notebook may involve several of these layers at once:
- model templates
- realized systems
- simulation specifications
- execution managers
- sweeps/runners
- dose events and datasets
- studies
- metrics

Review protocol:
1. Inspect the whole notebook and identify the execution path across cells.
2. Build a short layer map of the notebook before proposing fixes.
3. Locate the first failing cell and the upstream cells that define its inputs.
4. Classify the failure source: import/path, object creation, dimensions/units, API mismatch, solver/config, orchestration, dataset construction, or other.
5. Propose the smallest fix that restores consistent execution.
6. Preserve scientific intent and workflow choices unless they are themselves the direct source of failure.

If modifying cells:
- Touch all affected cells if necessary, but do not rewrite the notebook broadly.
- Keep consistency with successful cells that should remain valid.
- State explicitly which cells are causal upstream dependencies of the failure.
- After fixing, suggest one or two focused validation checks.

When useful, ask the user to provide the actual error output in the concrete prompt so the diagnosis can be grounded.

---

## Validation selection

Choose validation from the artifact and task scope, not from the workflow name alone.

- Python module/source changes: prefer `conda run -n om_env python tools/agent/env_check.py` plus focused `conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <focused-test-path-or-package>`.
- Notebook creation, editing, or repair: use `conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace`; use `inspect_notebook.py` first when diagnosing stale outputs or failures.
- R/PKNCA work: run `conda run -n om_env python tools/agent/preflight_runtime.py r pknca` before R-dependent validation.
- Modelica/FMU work: run `conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu` before FMU/OpenModelica-dependent validation.
- Prompt, guide, or documentation-only changes: static inspection is sufficient unless executable code or notebooks changed.

Report commands attempted, exit status, log paths when available, final status, and any blocker. Do not claim validation success when validation was blocked.
