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
