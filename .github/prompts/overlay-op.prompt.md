---
description: Overlay for notebooks that compare several operating points.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/overlay-op.prompt.md`.
- Short reference alias: `/overlay-op`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/overlay-op.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, and scientific constraints.
- This prompt only narrows the active task scope. Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: module, notebook, dataset/export, integration, documentation, or prompt file.

Use this overlay when the current notebook should compare several operating points while preserving the current workflow layer.

Overlay rules:
- Do not change the workflow layer already chosen by the user.
- Reuse existing model, system, simulation, or study objects.
- Make operating-point definitions explicit and inspectable.
- Keep result comparison compact.

When applied:
1. Identify what the notebook already uses as the base operating point.
2. Add only the cells required to define and simulate the additional operating points.
3. Present the comparison in a compact and technically clear way.
4. State assumptions explicitly.

---

## Overlay validation

This overlay refines presentation or interpretation only. It inherits validation from the active module or notebook prompt. If executable notebook cells are changed, validate with `tools/agent/run_notebook.py`; if Python source is changed, validate with focused `tools/agent/run_tests.py`.
