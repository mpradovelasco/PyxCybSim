---
description: Overlay for compact and consistent results presentation in notebooks.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/overlay-results.prompt.md`.
- Short reference alias: `/overlay-results`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/overlay-results.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, and scientific constraints.
- This prompt only narrows the active task scope. Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: module, notebook, dataset/export, integration, documentation, or prompt file.

Use this overlay when the notebook should improve or add result presentation while preserving the current workflow layer.

Overlay rules:
- Do not change the scientific layer or computation layer already chosen.
- Reuse existing outputs.
- Prefer compact, technical, and comparison-oriented presentation.
- Avoid decorative or verbose notebook content.

When applied:
1. Identify the outputs already available in the notebook.
2. Add only the presentation cells needed: compact tables, plots, or short interpretation notes.
3. Keep figures and summaries consistent with previous naming and units.
4. State any limitations of the presented outputs.

---

## Overlay validation

This overlay refines presentation or interpretation only. It inherits validation from the active module or notebook prompt. If executable notebook cells are changed, validate with `tools/agent/run_notebook.py`; if Python source is changed, validate with focused `tools/agent/run_tests.py`.
