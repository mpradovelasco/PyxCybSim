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

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.
- Use canonical `tools/agent/` scripts for validation when applicable.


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

## PyxCybSim execution constraints

This overlay refines presentation or intent only. It must not change the active workflow layer, validation layer, or scientific scope already selected by the base/model/workflow prompt.

- Follow `.github/copilot-instructions.md` as the execution authority.
- Preserve model definition, simulation execution, datasets/export, and metrics boundaries.
- Reuse existing notebook state and outputs when the overlay only concerns presentation.
- If the overlay modifies executable cells, inherit the notebook-validation contract from the active workflow and use `tools/agent/run_notebook.py` for final validation.
- Use minimal coherent diffs and avoid unrelated refactoring.
- If evidence is insufficient, stop and state exactly what is missing.