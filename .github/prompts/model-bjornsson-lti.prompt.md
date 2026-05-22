---
description: Base prompt for BjornssonBPNLTI notebook generation in PyxCybSim.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/model-bjornsson-lti.prompt.md`.
- Short reference alias: `/model-bjornsson-lti`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/model-bjornsson-lti.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.
- Use canonical `tools/agent/` scripts for validation when applicable.
- Inspect the current `core/models_py/models/bjornssonLTI.py` before editing or generating any dependent notebook code.
- If an attached file is named `bjornssonLTI_rev.py`, treat it as the source-equivalent revised content of `core/models_py/models/bjornssonLTI.py` for the purposes of this task. Do not create a new module named with the `_rev` suffix unless explicitly requested.

---

Use this prompt when the notebook is centered on the Bjornsson buprenorphine structural LTI model.

## Role

- Treat `BjornssonBPNLTI` as the primary scientific and structural context.
- Use the current module `core/models_py/models/bjornssonLTI.py` as the main source of truth for model semantics, API, states, inputs, units, and structural limitations.
- Prefer project-compatible imports, naming, parameter handling, and execution style.
- Do not infer outdated semantics from older notebooks if they conflict with the current model module.

## Model-specific context

- This module defines a structural LTI model in amount coordinates:
  `dA/dt = K A + B u(t)`.
- Keep the separation enforced by the module:
  - structural dynamics live in the model;
  - administration mapping is external;
  - dose-dependent bioavailability, covariates, and population equations are external.
- Prefer the module helpers when relevant:
  - `nominal_params()`;
  - `with_absorption_preset(...)`;
  - `make_model(...)`;
  - `system.core()` / the core realization stored in `system.mats.meta["core"]` when needed.
- Respect the model realizations:
  - core disposition: states `Ac, A2, A3` with input `u_c`;
  - extended realization: states `Ac, A2, A3, Aseq, Ad1, Ad2`;
  - extended default continuous input channels: `u_c, u_seq`;
  - default `Bext.shape == (6, 2)`;
  - default `input_names_ext == ("u_c", "u_seq")`.
- Use the core realization for intrinsic structural metrics and invariant analysis.
- Use the extended realization for route-dependent simulations and absorption-branch studies.

## Revised extended-input semantics

The current structural model retains three absorption/depot states but exposes only two default continuous input channels:

- `u_c(t)` injects directly into `Ac`;
- `u_seq(t)` injects into `Aseq`;
- `Ad1` and `Ad2` remain explicit first-order depot states in `Kext`, but in the default interface they are loaded externally by initial conditions or state jumps, not by separate continuous input channels.

Therefore, any route-specific `u(t)` callable for the default extended system must return a vector of shape `(2,)` with the ordering:

```python
np.array([u_c, u_seq], dtype=float)
```

Do not generate or preserve old extended input vectors of shape `(4,)` such as:

```python
np.array([u_c, u_seq, u_d1, u_d2], dtype=float)
```

unless the user explicitly requests a non-default input mapping and supplies or asks for an execution-layer `B_override`.

### Execution-layer override policy

- The default structural model must not be changed to reintroduce `u_d1` or `u_d2` channels.
- If a future analysis scientifically requires a different effective input matrix, implement it as an execution-layer/scenario-layer override, for example through `B_override` in `SimSpec` or through the project’s event/input compilation layers.
- Clearly document any such override in the notebook and validate the altered dimensions explicitly.
- Do not silently modify `bjornssonLTI.py` from a notebook task.

## Administration / preset policy

- Available presets are `"sl"`, `"q1w"`, and `"q4w"`.
- Presets may update branch kinetics and administration metadata.
- Do not assume that metadata fields such as `F`, `f_seq`, `f_d1`, `f_d2`, `tlag_seq`, or `D_seq` modify `K` unless the module explicitly does so.
- Construct route-dependent inputs and initial conditions externally, consistent with the selected preset.
- Do not encode lag windows, finite zero-order windows, dose-dependent bioavailability laws, or covariates inside structural model cells unless the user explicitly asks and provides the higher-level specification.

Recommended default route mapping in notebooks:

- SL:
  - `u_seq(t)` is the lagged finite zero-order sequential window into `Aseq`;
  - `Ad1` is loaded by initial condition or state jump;
  - `Ad2` is unused unless explicitly justified.
- Q1W:
  - `u_seq(t)` is the finite zero-order sequential window into `Aseq`, typically without lag;
  - `Ad1` is loaded by initial condition or state jump;
  - `Ad2` is unused unless explicitly justified.
- Q4W:
  - `u_seq(t) == 0` unless explicitly justified;
  - `Ad1` and `Ad2` are loaded by initial conditions or state jumps.

## Covariates, bioavailability, and population equations

- Keep all covariate and inter-individual variability logic outside `bjornssonLTI.py`.
- If the notebook implements Bjornsson population equations, keep the implementation explicit, documented, and unit-consistent.
- For log-normal individual parameters of the form `P_i = P_typical * exp(eta)`, treat `P_typical` as the conditional median, not the arithmetic mean.
- For Bernoulli covariates, document `p` as the probability of success.
- For triangular covariates, document the three arguments as minimum, mode, and maximum.

If dose-dependent or subject-dependent bioavailability functions are used, for example:

- `F_sl_dose(D)` or equivalent for SL;
- a Q1W function based on a logit relation, such as `F_q1w1(...)`, `q1w_f_seq(...)`, or a raw `_logit` helper;

then:

1. Use names that distinguish raw logits from fractions after inverse-logit.
2. Compute subject-specific or dose-specific values at the correct level.
3. Do not freeze a subject-specific bioavailability value in a shared `SimSpec`.
4. If grouping is used for efficiency, include all variables on which the generated `A0` and `u(t)` depend in the grouping key.
5. If random effects enter a bioavailability function, compute the route mapping per subject/case unless the random effect is explicitly fixed.

## Notebook policy

- Generate only what is explicitly requested.
- Keep the notebook executable top to bottom.
- Keep code cells focused and markdown short.
- Do not invent pharmacokinetic assumptions that are not already present in the attached module, current notebook, cited user specification, or user request.
- Preserve unit semantics explicitly.
- Use exact names from the current module for states, inputs, helpers, and metadata.
- Prefer route-generic helpers for constructing route-specific `A0` and `u(t)` so that SL, Q1W, and Q4W remain consistent.
- Avoid duplicated route-specific helper functions unless they are intentionally specialized and documented.

If extending an existing notebook:

1. Inspect current cells first.
2. Preserve existing imports, names, and established narrative unless they are clearly inconsistent with the current model module.
3. Keep consistency with previous model-construction and simulation cells.
4. Replace old 4-channel extended input assumptions with the current 2-channel default interface.
5. Append or insert focused cells instead of rewriting unrelated content.
6. Distinguish clearly between structural-default analyses and preset-activated route simulations.
7. Preserve outputs and validated analysis where possible, but update obsolete assertions, markdown, and helper names.

## Required BjornssonLTI notebook checks

When a notebook uses the extended realization, add or preserve explicit checks near model construction:

```python
assert system_ext.mats.B.shape == (6, 2)
assert tuple(system_ext.mats.meta["input_names"]) == ("u_c", "u_seq")
assert tuple(system_ext.mats.meta["state_names"]) == ("Ac", "A2", "A3", "Aseq", "Ad1", "Ad2")
```

For every route-specific callable `u(t)` used with the default extended realization, validate:

```python
u0 = np.asarray(u_callable(float(t0)), dtype=float)
assert u0.shape == (2,)
assert np.all(np.isfinite(u0))
```

When direct depot branches are used, validate that `Ad1` and `Ad2` are loaded through `A0` or state jumps, not through missing default input channels.

When route-level dataframes are concatenated, validate schema consistency so that route-specific columns such as `F_route`, `f_seq`, `f_d1`, and `f_d2` are not accidentally `NaN` due to inconsistent dataframe construction.

## Output discipline

- Start with a short plan.
- Then generate or modify notebook cells.
- State the chosen realization (`core` or `extended`) when it matters.
- Clearly mark assumptions and reusable pieces that could later move into Python modules.
- Report any model-layer inconsistency separately; do not patch `bjornssonLTI.py` from a notebook task unless explicitly requested.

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
