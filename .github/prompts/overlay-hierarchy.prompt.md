---
description: Overlay for cohort/subject/therapy hierarchy in notebooks.
---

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

- Start by identifying the affected architectural layer: foundations, domain model, scenario inputs, scenario execution, datasets/export, metrics, R/Modelica integration, tests, docs, or infrastructure.
- Inspect the referenced files before editing. Treat user-provided files and project sources as authoritative.
- Preserve separation between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve public APIs, import paths, units, dimensions, and numerical behavior unless the user explicitly requests a change.
- Use minimal coherent diffs. Do not reformat or refactor unrelated files.
- For Python code, prefer explicit contracts, top-level picklable functions when multiprocessing may apply, type hints where useful, concise technical docstrings, and deterministic behavior.
- When adding or changing behavior, add or update the smallest relevant tests and state the exact validation command.
- If evidence is insufficient, stop and state exactly what is missing instead of inventing implementation details.
