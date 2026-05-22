---
description: Workflow prompt for preparing and using PKNCA-oriented datasets in PyxCybSim.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/flow-pknca.prompt.md`.
- Short reference alias: `/flow-pknca`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/flow-pknca.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.
- Use canonical `tools/agent/` scripts for validation when applicable.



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

This prompt narrows the working mode. The execution authority remains `.github/copilot-instructions.md`.

- Start by identifying the affected architectural layer: foundations, domain model, scenario inputs, scenario execution, datasets/export, metrics, R/Modelica integration, tests, docs, or infrastructure.
- Inspect the referenced files before editing. Treat user-provided files and project sources as authoritative.
- Preserve separation between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve public APIs, import paths, units, dimensions, and numerical behavior unless the user explicitly requests a change.
- Use minimal coherent diffs. Do not reformat or refactor unrelated files.
- For Python code, prefer explicit contracts, top-level picklable functions when multiprocessing may apply, type hints where useful, concise technical docstrings, and deterministic behavior.
- When validation is required, prefer the canonical scripts under `tools/agent/` instead of manually composing equivalent commands.
- Do not convert environment/runtime failures into project-code changes. First distinguish missing packages, shell activation, R/PKNCA, OpenModelica/FMUs, permissions, stale outputs, or project logic.
- If evidence is insufficient, stop and state exactly what is missing instead of inventing implementation details.

---
## Mandatory execution validation before completion

For PKNCA-oriented notebook work, validate both notebook execution and the external R/PKNCA runtime when that runtime is part of the task.
Use canonical tools from the repository root:

```powershell
conda run -n om_env python tools/agent/preflight_runtime.py r pknca
conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace
```

Rules:
1. Run the R/PKNCA preflight before full notebook execution whenever the notebook calls PKNCA, R scripts, `rpy2`, or `core.models_r` PKNCA wrappers.
2. Full top-to-bottom execution with `tools/agent/run_notebook.py` is the validation authority. Partial interactive execution is debugging only.
3. Validate exported PKNCA tables using notebook-local checks or existing project tests when available. Do not infer PKNCA compatibility from column names alone if unit or ID semantics are involved.
4. If validation fails, distinguish clearly among project-code errors, dataset/column semantics, R installation, missing R packages, `rpy2`, and path/permission failures.
5. If execution is blocked, report the exact command, exit status, log path, and minimal user action required. Do not claim execution success.

Final response must include:
- notebook path and execution scope;
- PKNCA/R preflight command and status, if applicable;
- notebook execution command, log path, and exit status;
- errors found and fixes applied;
- final validation status;
- remaining limitations, if any.
