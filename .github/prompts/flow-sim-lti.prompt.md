---
description: Workflow prompt for linear experiments using simulation_manager.
---

Use this workflow when the notebook should be organized around the PyxCybSim linear simulation manager layer.

Primary reference:
- `SimulationManager_LinModel.ipynb`

Scope:
- Prefer SimSpec-like setup, manager-driven execution, and manager-compatible result inspection.
- Keep the notebook in the simulation_manager layer unless the user explicitly asks to switch to sweeps, datasets, or declarative studies.
- Reuse existing model/system objects if already present in earlier cells.

When extending a notebook incrementally:
1. Inspect prior cells and detect existing model/system objects.
2. Add cells that wrap or extend the existing workflow through simulation_manager.
3. Avoid redoing low-level model construction if it already exists.
4. Preserve execution order and top-to-bottom consistency.

Preferred additions:
- simulation specification
- manager invocation
- scenario variations
- compact comparison outputs
- short notes about possible migration to sweeps or studies later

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
