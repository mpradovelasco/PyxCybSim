---
description: Action prompt for extending an existing notebook without breaking its structure.
---

Use this action prompt when the user wants to add new capabilities or analyses to the current notebook while preserving consistency with previous cells.

Action rules:
- Inspect the current notebook first.
- Preserve existing imports, variables, helper functions, and narrative unless clearly inconsistent.
- Add targeted cells instead of broad rewrites.
- Respect the active model prompt, workflow prompt, and overlays.

When applied:
1. Identify insertion points.
2. Add only the cells needed for the requested extension.
3. Keep the notebook executable top to bottom after the change.
4. Flag duplicated logic that could later move to a module, but do not refactor it unless asked.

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
