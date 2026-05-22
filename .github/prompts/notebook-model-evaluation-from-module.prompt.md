---
description: Prompt for generating a rigorous PyxCybSim structural and simulation evaluation notebook from an attached model module.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/notebook-model-evaluation-from-module.prompt.md`.
- Short reference alias: `/notebook-model-evaluation-from-module`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/notebook-model-evaluation-from-module.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.
- Use canonical `tools/agent/` scripts for validation when applicable.


Use this prompt when the goal is to create or extend a notebook that performs a **technical and structural evaluation** of a PyxCybSim model from its Python module.

Role:
- Treat the attached model module as the primary source of truth.
- Infer workflow, structure, and semantics from the module before generating cells.
- Adapt automatically to the detected model type:
  - LinModel (LTI)
  - NonLinModel
  - HybridLinNLModel
- Use PyxCybSim-native APIs, units, naming, and simulation managers.

Primary notebook goal:
Create a notebook that enables:
1. correct model instantiation,
2. reproducible simulation,
3. **structural inspection of the system**,  
4. **quantitative PK analysis (Vss, Vz, AUC, etc.)**,  
5. optional comparison with related models,
6. minimal but meaningful visualization.

Notebook policy:
- Keep the notebook executable from top to bottom.
- Keep markdown concise, technical, and focused.
- Do not invent model semantics or observables not present in the module.
- Preserve and respect unit consistency explicitly.
- Prefer one centralized configuration cell.
- Prefer small, readable cells.

Mandatory first step:
Before writing notebook cells, inspect the module and extract:
- model factory / builder API,
- parameter dataclass and defaults,
- core vs extended realizations (if available),
- state names and input dimension,
- observable metadata (C, meta['Cs'], etc.),
- canonical units,
- correct simulation path (SimulationManager vs direct simulate).

---

Required notebook structure:

### 1. Short plan cell
- Describe scope.
- List sections explicitly.

---

### 2. Imports
- Use PyxCybSim-consistent imports.
- Only import what is used.

---

### 3. Editable configuration cell
Centralize all user-editable controls:
- parameter overrides,
- simulation time grid,
- initial condition,
- input/regimen definition,
- realization selection (core/extended),
- flags for optional analysis (metrics, comparison, sensitivity).

---

### 4. Model inspection and instantiation
- Build parameter object.
- Display effective parameters.
- Instantiate model and system.
- Explicitly select core or extended realization if applicable.
- Display:
  - state names,
  - input names,
  - observable names,
  - matrix shapes (for LTI/hybrid).

---

### 5. Structural inspection (mandatory)
For models with explicit structure (especially LTI/hybrid):

- Extract K, B (and C if available).
- Verify:
  - Metzler structure,
  - diagonal negativity,
  - column mass balance.
- Identify:
  - systemic block,
  - pre-systemic compartments,
  - depot.
- Clearly describe structure in minimal markdown.

---

### 6. Simulation setup
- Build a clear, editable time grid.
- Construct input consistent with model expectations:
  - direct u(t), or
  - dose events (preferred when applicable).
- Keep structure-input separation explicit.

---

### 7. Simulation execution
- Run a baseline simulation.
- Use appropriate engine:
  - SimulationManager (LTI),
  - SimulationManagerNL,
  - SimulationManagerSplit.
- Preserve units in outputs when possible.

---

### 8. Observables and outputs
- Use C / meta['Cs'] / model metadata where available.
- Avoid ad hoc derived variables unless clearly justified.
- If observables are missing, state it explicitly.

---

### 9. Plots
Produce a minimal, clear set of plots:
- states,
- observables,
- optional input profile.
Rules:
- one figure per concept,
- readable labels with units,
- avoid overloaded plots.

---

### 10. PK metrics (mandatory for LTI when feasible)
Compute and report:

- AUC, AUMC (moment-based),
- Vss (matrix-based),
- Vz (terminal mode),
- optionally CL, MRT.

Use PyxCybSim utilities (e.g., ltimetrics).

---

### 11. Spectral / structural diagnostics
- Compute eigenvalues of K.
- Identify terminal mode.
- Detect possible flip-flop behavior.
- Provide a minimal interpretation.

---

### 12. Optional comparison (if relevant)
If a related model exists (e.g., baseline vs extended):

- Instantiate both.
- Run identical simulations.
- Compare:
  - trajectories,
  - metrics (Vss, Vz),
  - terminal slopes.

Do not assume comparison unless clearly meaningful.

---

### 13. Optional sensitivity exploration
Perform a small, focused parameter variation on key parameters:
- absorption parameters,
- transfer rates,
- elimination.

Show impact on:
- peak,
- terminal phase,
- Vz vs Vss.

Keep this section compact.

---

### 14. Minimal dataset export
- Export a minimal reusable dataset:
  - time,
  - key states/observables,
  - minimal metadata.
- Use project dataset helpers if appropriate.
- Show preview before saving.

---

### 15. Final interpretation cell
Summarize:
- model instantiated,
- structure identified,
- main simulation behavior,
- key metrics,
- main parameters to tune next.

---

Output discipline:
- Start with plan.
- Generate cells in execution order.
- Keep everything runnable.
- State assumptions explicitly.
- Follow module API strictly.

---

Preferred defaults:
- one baseline configuration,
- one simulation,
- small number of plots,
- metrics computed once,
- minimal sensitivity (if included).

---

When extending an existing notebook:
1. Inspect current content first.
2. Preserve structure unless inconsistent.
3. Add focused sections.
4. Avoid duplication.

---

What to avoid:
- Do not assume model family beyond module content.
- Do not embed population/covariate logic unless present.
- Do not overbuild dataset export.
- Do not generate long prose.
- Do not silently change units.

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
