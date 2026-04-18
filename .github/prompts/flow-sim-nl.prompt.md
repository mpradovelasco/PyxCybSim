---
description: Workflow prompt for nonlinear experiments using simulation_manager.
---

Use this workflow when the notebook should be organized around the PyxCybSim nonlinear simulation manager layer.

Primary reference:
- `SimulationManager_NonLinModel.ipynb`

Scope:
- Prefer manager-driven nonlinear execution, explicit simulation specs, and manager-compatible inspection.
- Keep the notebook in the simulation_manager nonlinear layer unless the user explicitly requests sweeps, datasets, or higher-level studies.
- Reuse model/system objects from earlier cells when available.

When extending incrementally:
1. Inspect prior cells and detect model/system objects and helper utilities.
2. Add focused simulation_manager cells that preserve notebook consistency.
3. Avoid rewriting low-level model cells unless required to fix a real inconsistency.
4. State numerical assumptions explicitly.

Preferred additions:
- simulation spec construction
- manager-based execution
- scenario variations
- compact comparison outputs
- short note on when a study or sweep layer would be preferable
