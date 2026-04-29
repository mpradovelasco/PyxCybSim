---
description: Overlay for notebooks that compare several operating points.
---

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

## PyxCybSim execution constraints

- Start by identifying the affected architectural layer: foundations, domain model, scenario inputs, scenario execution, datasets/export, metrics, R/Modelica integration, tests, docs, or infrastructure.
- Inspect the referenced files before editing. Treat user-provided files and project sources as authoritative.
- Preserve separation between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve public APIs, import paths, units, dimensions, and numerical behavior unless the user explicitly requests a change.
- Use minimal coherent diffs. Do not reformat or refactor unrelated files.
- For Python code, prefer explicit contracts, top-level picklable functions when multiprocessing may apply, type hints where useful, concise technical docstrings, and deterministic behavior.
- When adding or changing behavior, add or update the smallest relevant tests and state the exact validation command.
- If evidence is insufficient, stop and state exactly what is missing instead of inventing implementation details.
