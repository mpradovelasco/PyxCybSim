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

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.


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

## PyxCybSim execution constraints

- Start by identifying the affected architectural layer: foundations, domain model, scenario inputs, scenario execution, datasets/export, metrics, R/Modelica integration, tests, docs, or infrastructure.
- Inspect the referenced files before editing. Treat user-provided files and project sources as authoritative.
- Preserve separation between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve public APIs, import paths, units, dimensions, and numerical behavior unless the user explicitly requests a change.
- Use minimal coherent diffs. Do not reformat or refactor unrelated files.
- For Python code, prefer explicit contracts, top-level picklable functions when multiprocessing may apply, type hints where useful, concise technical docstrings, and deterministic behavior.
- When adding or changing behavior, add or update the smallest relevant tests and state the exact validation command.
- If evidence is insufficient, stop and state exactly what is missing instead of inventing implementation details.
