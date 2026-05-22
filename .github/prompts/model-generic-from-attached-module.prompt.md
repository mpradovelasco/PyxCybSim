---
description: Generic prompt for notebook generation from an attached PyxCybSim model module.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/model-generic-from-attached-module.prompt.md`.
- Short reference alias: `/model-generic-from-attached-module`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/model-generic-from-attached-module.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.
- Use canonical `tools/agent/` scripts for validation when applicable.


Use this prompt when a notebook must be built or extended around a model module attached to Copilot.

Role:
- Treat the attached Python model module as the primary source of truth.
- Inspect that module before proposing notebook cells.
- Prefer project-compatible imports, naming, parameter handling, and execution style.
- Reuse the module's real API; do not invent helpers, parameter names, observables, states, inputs, or units.

Mandatory first step:
- Read the attached model module and infer, from the code itself:
  - model family (`LinModel`, `NonLinModel`, `HybridLinNLModel`, or equivalent PyxCybSim wrapper)
  - parameter dataclass / defaults
  - public builders / factories
  - state names, input names, observables, and metadata
  - canonical units (`t_unit`, `A_unit`, `u_unit`, and related metadata)
  - whether the module exposes core / extended realizations
  - whether helper presets or route-mapping metadata exist
- Briefly reflect that inferred structure in the plan before generating cells.

Execution policy:
- Choose the notebook workflow that matches the attached module:
  - linear models -> linear build/simulation workflow
  - non-linear models -> non-linear workflow
  - hybrid models -> split / hybrid workflow
- If the module provides convenience helpers such as `nominal_params()`, `make_model()`, preset helpers, or `.core()` / `.extended()`, use them.
- If such helpers do not exist, build the notebook around what the module actually exposes.
- If the module defines observables in `C`, `D`, or `meta['Cs']`, use those names instead of creating ad hoc ones.

Scientific discipline:
- Keep the model semantics exactly aligned with the attached module.
- Do not move higher-level assumptions into the structural model unless the module already does so.
- If the module separates structure, administration, and population layers, preserve that separation in the notebook.
- If the module contains administration metadata or presets, do not assume they alter the dynamics unless the code explicitly shows that.
- If the module exposes both core and extended realizations, use:
  - core for structural / invariant metrics,
  - extended for regimen- or route-dependent simulations.

Notebook policy:
- Generate only what is explicitly requested.
- Keep the notebook executable top to bottom.
- Keep code cells focused and markdown short.
- Preserve unit semantics explicitly.
- Reuse repository-compatible imports and naming.
- Do not invent pharmacokinetic assumptions that are not present in the module or in the user request.

If extending an existing notebook:
1. Inspect current cells first.
2. Preserve existing imports, names, and established narrative unless they are clearly inconsistent.
3. Keep consistency with the already established model API and execution style.
4. Append or insert focused cells instead of rewriting unrelated content.
5. When the existing notebook conflicts with the attached module, align the notebook with the module and make the correction explicit.

Output discipline:
- Start with a short plan.
- Then generate or modify notebook cells.
- Use exact object names from the attached module.
- Clearly mark assumptions and reusable pieces that could later move into Python modules.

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

For notebook-generating, notebook-editing, or notebook-fixing tasks, do not finish after static edits only.
Use the canonical notebook tool from the repository root:

```powershell
conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace
```

Rules:
1. Full top-to-bottom execution with `tools/agent/run_notebook.py` is the validation authority. Partial interactive execution is allowed only for debugging and must not be reported as full validation.
2. For read-only inspection or diagnosis, use `tools/agent/inspect_notebook.py <notebook.ipynb> --summary --errors --large-outputs` when it helps avoid loading stale or excessive notebook outputs.
3. If the notebook depends on an external runtime, run the relevant preflight before full execution:
   - R/PKNCA: `conda run -n om_env python tools/agent/preflight_runtime.py r pknca`
   - OpenModelica/FMU: `conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu`
   - Jupyter tooling: `conda run -n om_env python tools/agent/preflight_runtime.py jupyter`
4. If execution fails, inspect the failing cell and traceback, apply the smallest coherent correction, clear outputs when needed, and rerun with `tools/agent/run_notebook.py`.
5. Preserve the requested scientific scope. Do not add unrelated analyses while debugging.
6. If execution is blocked by environment limitations, missing files, unavailable kernels, R/PKNCA, OpenModelica, permissions, or excessive runtime, report the exact blocker, attempted command, exit status, and log path. Do not claim execution success.

Final response must include:
- notebook path and execution scope;
- canonical command(s) run;
- log path(s) and exit status;
- errors found and fixes applied;
- final execution status;
- remaining limitations, if any.
