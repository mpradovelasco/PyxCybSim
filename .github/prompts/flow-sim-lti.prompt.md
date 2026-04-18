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
