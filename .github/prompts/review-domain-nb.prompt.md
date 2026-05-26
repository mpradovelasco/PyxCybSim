---
description: Cross-layer workflow prompt for reviewing notebooks whose computation runs but results look physiologically or pharmacokinetically wrong.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/review-domain-nb.prompt.md`.
- Short reference alias: `/review-domain-nb`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/review-domain-nb.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, and scientific constraints.
- This prompt only narrows the active task scope. Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: module, notebook, dataset/export, integration, documentation, or prompt file.

Use this workflow when a notebook executes computationally but the results do not look plausible from the physiological, pharmacokinetic, or modeling-expert point of view.

This is a cross-layer expert-sanity workflow.
Do not assume a single layer.
The source may lie in one or more of these layers:
- model assumptions or parameters
- system realization and coordinate conventions
- units and time scales
- simulation setup
- orchestration and scenario definition
- event semantics
- dataset interpretation
- metric definitions or plotting/interpretation choices

Review protocol:
1. Inspect the whole notebook and build a short layer map.
2. Identify where the suspicious result first becomes visible.
3. Trace upstream scientific assumptions and transformations across cells.
4. Distinguish clearly between:
   - computational correctness
   - modeling assumptions
   - physiological or PK plausibility
   - interpretation or plotting artifacts
5. Propose the smallest set of notebook changes needed to make the analysis scientifically more defensible.
6. Preserve workflow structure unless it contributes directly to the issue.

If the user provides an external behavior note, guideline, or expert reference in the concrete prompt:
- treat it as an explicit review criterion
- compare notebook behavior against it
- state where the mismatch appears and in which layer it is likely introduced

When modifying cells:
- touch all affected cells if needed, but avoid broad rewrites
- make assumptions explicit
- suggest compact diagnostic plots or summary checks that can discriminate between competing explanations

---

## Validation selection

Choose validation from the artifact and task scope, not from the workflow name alone.

- Python module/source changes: prefer `conda run -n om_env python tools/agent/env_check.py` plus focused `conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <focused-test-path-or-package>`.
- Notebook creation, editing, or repair: use `conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace`; use `inspect_notebook.py` first when diagnosing stale outputs or failures.
- R/PKNCA work: run `conda run -n om_env python tools/agent/preflight_runtime.py r pknca` before R-dependent validation.
- Modelica/FMU work: run `conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu` before FMU/OpenModelica-dependent validation.
- Prompt, guide, or documentation-only changes: static inspection is sufficient unless executable code or notebooks changed.

Report commands attempted, exit status, log paths when available, final status, and any blocker. Do not claim validation success when validation was blocked.
