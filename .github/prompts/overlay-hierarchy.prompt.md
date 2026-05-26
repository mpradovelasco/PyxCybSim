---
description: Overlay for cohort/subject/therapy hierarchy in notebooks.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/overlay-hierarchy.prompt.md`.
- Short reference alias: `/overlay-hierarchy`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/overlay-hierarchy.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, and scientific constraints.
- This prompt only narrows the active task scope. Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: module, notebook, dataset/export, integration, documentation, or prompt file.

Use this overlay when the notebook should add or refine cohort, subject, or therapy hierarchy while preserving the current workflow layer.

Overlay rules:
- Do not change the current workflow layer.
- Keep the hierarchy explicit and easy to inspect.
- Reuse existing scientific objects, simulation definitions, and outputs when possible.
- Avoid hidden defaults.

When applied:
1. Identify the current experimental hierarchy already present.
2. Add focused cells for cohorts, subjects, therapies, or related summaries.
3. Keep execution order top-to-bottom consistent.
4. Make assumptions and hierarchy semantics explicit.

---

## Overlay validation

This overlay refines presentation or interpretation only. It inherits validation from the active module or notebook prompt. If executable notebook cells are changed, validate with `tools/agent/run_notebook.py`; if Python source is changed, validate with focused `tools/agent/run_tests.py`.
