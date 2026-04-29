---
description: Workflow prompt for hybrid experiments using the split/hybrid simulation manager layer.
---

Use this workflow when the notebook should be organized around the hybrid or split simulation-manager layer.

Primary reference:
- `SimulationManager_Hybrid.ipynb`

Scope:
- Prefer manager-driven hybrid execution, explicit split-related options, and compact comparison of hybrid runs.
- Reuse earlier model/system cells where possible.
- Avoid switching to sweeps, datasets, or studies unless explicitly requested.

When extending incrementally:
1. Inspect the current notebook and identify hybrid-related objects already defined.
2. Add only the cells needed for the new hybrid analysis.
3. Preserve any already-established naming and solver conventions.
4. Explicitly state assumptions about solver settings, unit handling, and scenario structure.

Useful additions:
- hybrid simulation spec setup
- comparison of solver or policy settings
- result inspection plots
- short note on whether the notebook should later migrate to a higher-level experimental layer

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
