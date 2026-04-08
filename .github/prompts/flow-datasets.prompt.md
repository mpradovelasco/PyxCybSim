---
description: Workflow prompt for dose events, cohorts, therapies, and datasets.
---

Use this workflow when the notebook should build experiments involving cohorts, subjects, therapies, dose events, and dataset generation.

Primary reference:
- `Hybrid_dataset.ipynb`

Scope:
- Prefer explicit event definition, experimental hierarchy, simulation execution, and dataset export or inspection.
- Reuse existing model/system or simulation-manager cells when already defined.
- Keep event semantics explicit and avoid silently changing dosing conventions.

When extending incrementally:
1. Inspect notebook structure and detect the current experimental hierarchy.
2. Add focused cells for cohorts, subjects, therapies, events, datasets, or presentation.
3. Reuse previous definitions whenever possible.
4. Keep the notebook executable top to bottom.

Preferred additions:
- cohort/subject/therapy structures
- dose event definitions
- execution across the hierarchy
- dataset generation
- compact result tables and plots
