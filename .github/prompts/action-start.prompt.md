---
description: Action prompt for creating the initial notebook scaffold or starter cells.
---

Use this action prompt when the user wants the first cells of a notebook or the first minimal executable scaffold.

Action rules:
- Work incrementally.
- Do not overbuild the notebook.
- Prefer a minimal but executable skeleton that can be extended later.
- Respect the active model prompt, workflow prompt, and any overlay already chosen.

When applied:
1. Create the smallest useful top-to-bottom executable starting point.
2. Include only essential markdown.
3. Keep cell roles explicit.
4. Mention the next natural extension points.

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
