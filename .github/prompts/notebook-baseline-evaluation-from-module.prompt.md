---
description: Prompt for generating a compact but complete PyxCybSim model-evaluation notebook from an attached model module.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/notebook-baseline-evaluation-from-module.prompt.md`.
- Short reference alias: `/notebook-baseline-evaluation-from-module`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/notebook-baseline-evaluation-from-module.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.
- Use canonical `tools/agent/` scripts for validation when applicable.


Use this prompt when the goal is to create or extend a notebook that evaluates a PyxCybSim model end to end from its attached Python module.

Role:
- Treat the attached model module as the primary source of truth.
- Infer the correct workflow from the module itself before generating cells.
- Adapt to the model type actually found in the module:
  - LinModel / structural LTI
  - NonLinModel
  - HybridLinNLModel
- Prefer project-compatible imports, units, naming, simulation managers, dataset helpers, and plotting style.

Primary notebook goal:
Create a notebook that makes it easy to:
1. instantiate the model correctly,
2. simulate it on a standard but easy-to-edit time range,
3. compute and plot the main observables clearly,
4. export a minimal dataset suitable for later reuse.

Notebook policy:
- Generate only what is needed for the requested workflow.
- Keep the notebook executable from top to bottom.
- Keep markdown concise and technical.
- Do not invent model semantics, routes, covariates, or observables that are not present in the attached module or explicitly requested.
- Preserve unit semantics explicitly.
- Prefer parameters and ranges grouped in one editable configuration cell.
- Prefer small, readable cells over large monolithic cells.

Mandatory first step:
Before writing notebook cells, inspect the attached model module and extract:
- the model factory or builder entry points,
- the parameter dataclass and its nominal/default constructor if present,
- whether the model exposes core and/or extended realizations,
- the input dimensionality and expected input meaning,
- available observable metadata in mats.C / mats.meta['Cs'] / model metadata,
- canonical units for time, amount, input, and outputs when available,
- the appropriate simulation path:
  - direct system.simulate(...), or
  - SimulationManager / SimulationManagerNL / SimulationManagerSplit.

Required notebook structure:

1. Short plan cell
- Briefly state the notebook scope.
- Explicitly list the workflow sections that will follow.

2. Imports
- Use PyxCybSim imports consistent with the detected model type.
- Import plotting and dataset helpers only if used.
- Avoid redundant imports.

3. Editable configuration cell
Include a single early cell collecting the main user-editable controls, such as:
- parameter overrides,
- simulation time range,
- number of samples or output grid,
- initial condition,
- input/regimen definition,
- selected realization (core or extended if applicable),
- output/export switches,
- dataset path or filename.

This cell should be the main place the user edits first.

4. Model inspection and instantiation
- Build the nominal or configured parameter object.
- Show the effective parameter object clearly.
- Instantiate the model and system using the module’s real public API.
- If the model has core/extended realizations, make the selection explicit and visible.
- Print or display basic structural information:
  - state names,
  - input names,
  - observable names if available,
  - matrix shapes for LTI/hybrid models.

5. Simulation setup
- Construct a standard default time grid that is easy to edit later.
- Keep it moderate and readable, not over-engineered.
- Build the input exactly in the form expected by the model and solver.
- If the attached module separates structure from administration mapping, keep input construction outside the model definition.
- If dose events are more natural than direct u(t), prefer the PyxCybSim dose-event path.

6. Simulation execution
- Run one baseline simulation cleanly.
- Use the numerically appropriate engine for the detected model type.
- Keep solver options explicit only when needed.
- Preserve units in user-facing outputs whenever practical.

7. Observable construction
- Derive observables only from structures actually available in the module or directly implied by it.
- Prefer explicit computation using C / meta['Cs'] / named observables rather than ad hoc formulas.
- If no observable metadata exists, state that clearly and use only states unless the user explicitly requests an additional derived observable.

8. Clear plots
- Produce a small set of clear plots with readable labels and legends.
- Prefer one figure per conceptual group:
  - states,
  - observables,
  - optional input profile.
- Use axis labels with units when known.
- Avoid overloaded figures.
- If scales differ strongly, separate plots or use a justified log scale.

9. Minimal dataset export
- Build a minimal dataset from the baseline run.
- Export only what is necessary for reuse:
  - time,
  - key states and/or observables,
  - minimal identifying metadata.
- Use the project dataset/export helpers when appropriate.
- Keep the export example simple and easy to adapt.
- Clearly show the resulting table preview before saving.

10. Final short interpretation cell
- Summarize what was instantiated,
- what was simulated,
- which observables were plotted,
- and what file/table was exported.
- Mention the main knobs the user is expected to edit next.

Output discipline:
- Start with a short plan.
- Then generate notebook cells in execution order.
- Keep the notebook directly runnable.
- Mark any assumption explicitly.
- Reuse the attached module API faithfully.
- If something important is missing in the module, say so instead of inventing it.

Preferred defaults for a first evaluation notebook:
- one baseline parameter set,
- one baseline input/regimen,
- one moderate time horizon,
- one simulation,
- a small number of plots,
- one minimal export example.

When extending an existing notebook:
1. Inspect current cells first.
2. Preserve existing imports, variable names, and narrative unless clearly inconsistent.
3. Add focused sections instead of rewriting unrelated ones.
4. Do not duplicate prior simulation or plotting logic unless replacing it is necessary.

What to avoid:
- Do not hard-code assumptions about a specific model family unless the attached module supports them.
- Do not embed population equations, covariates, lag windows, or route logic inside the structural model unless the module already does so.
- Do not overbuild the dataset export.
- Do not generate decorative markdown or long prose.
- Do not silently switch units.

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
