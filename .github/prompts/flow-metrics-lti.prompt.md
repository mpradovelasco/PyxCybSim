---
description: Workflow prompt for LTI metrics pattern notebooks in PyxCybSim.
---

Use this workflow when the notebook should compute or inspect LTI metrics patterns from PyxCybSim linear systems.

Primary reference:
- `Metrics_Pattern.ipynb` if available in the workspace.

Scope:
- Prefer explicit LTI-system-based metric construction, metric evaluation, and compact interpretation.
- If the reference notebook is not present, state that explicitly and proceed conservatively.
- Reuse existing linear model/system cells already present.

When extending incrementally:
1. Inspect the notebook and find current linear-system and metric-related cells.
2. Add only the metric cells needed for the requested extension.
3. State assumptions on coordinates, units, and metric definitions explicitly.
4. Keep code organized so the metric logic can later migrate into reusable modules.

Preferred additions:
- metric definition cell
- metric computation over scenarios or parameter sets
- compact tables or plots
- short interpretation of metric behavior within stated assumptions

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
