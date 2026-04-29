---
description: Workflow prompt for preparing and using PKNCA-oriented datasets in PyxCybSim.
---

Use this workflow when the notebook should prepare datasets suitable for PKNCA-oriented analysis from PyxCybSim outputs.

Primary reference:
- `PKNCA_dataset.ipynb` if available in the workspace.

Scope:
- Prefer explicit data preparation steps from simulated or exported PyxCybSim data toward PKNCA-ready structures.
- If the reference notebook is not present, state that explicitly and proceed conservatively.
- Reuse any existing cohort, subject, therapy, event, or dataset cells already present.

When extending incrementally:
1. Inspect the notebook and locate the current dataset-producing cells.
2. Add only the transformations needed for PKNCA-ready data preparation or inspection.
3. Preserve unit semantics and dataset column meaning explicitly.
4. Keep the notebook top-to-bottom executable.

Preferred additions:
- dataset extraction or transformation
- validation of required columns and semantics
- compact summaries or inspection tables
- note on assumptions made for PKNCA compatibility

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
