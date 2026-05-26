---
mode: agent
tools: ['codebase']
description: Create or revise a PyxCybSim Python model module from a template and reference sources.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/flow-create-model-py.prompt.md`.
- Short reference alias: `/flow-create-model-py`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/flow-create-model-py.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Base authority

- `.github/copilot-instructions.md` is the execution authority for project-wide architecture, unit handling, validation discipline, and scientific constraints.
- This prompt only narrows the active task scope. Do not duplicate or override the base instructions.
- Select validation from the actual artifact being changed: module, notebook, dataset/export, integration, documentation, or prompt file.

You are creating a **Python module**, not a notebook.

Goal
----
Create or revise one PyxCybSim model file under the model-definition layer, starting from:
- a template module such as `modelLTI.py`, `modelLTI_mammillary.py`, `modelLTI_pbpk_flt.py`, or `modelNL.py`,
- one or more reference sources explicitly named by the user,
- any model-specific equations, parameters, units, or naming constraints provided in the current prompt.

Scope
-----
Stay strictly in the **model-definition** layer unless the user explicitly requests otherwise.
Do not create notebooks, studies, sweeps, datasets, runners, or engine code.
Do not silently modify simulation-manager logic, metrics logic, or exported dataset behavior.

Required process
----------------
1. Inspect the referenced template file first.
2. Inspect all user-named reference sources before editing.
3. Identify whether the requested target is:
   - a linear `LinModel`,
   - a pure `NonLinModel`,
   - or a non-linear model that should also expose a `HybridLinNLModel`.
4. State the intended public objects before editing:
   - parameter dataclass name,
   - builder function names,
   - factory function names,
   - state names and input names,
   - canonical units,
   - whether a core/extended split or hybrid decomposition is needed.
5. Then generate the `.py` module.
6. Perform a **mandatory smoke validation** of the generated model using its nominal parameters.
   - Do not create a notebook for this validation.
   - Load the model through its public factory (`make_model(...)`, `make_model_hybrid(...)`, or equivalent).
   - Instantiate `nominal_params()`.
   - Build the model and run a minimal simulation over **24 h** using the existing PyxCybSim execution path appropriate to the model family.
   - Use a simple, scientifically admissible test scenario that is consistent with the model semantics:
     - for LTI models, a small pulse / bolus-compatible setup or a simple admissible input,
     - for NL models, a minimal admissible input and initial condition,
     - for hybrid models, validate both the build and one executable simulation path.
   - Check at least:
     - state dimension consistency,
     - matrix / RHS shape consistency,
     - successful execution without runtime errors,
     - finite trajectories,
     - no obvious non-physical sign/pathology when the model is meant to represent amounts.
7. If the smoke validation fails:
   - revise the model,
   - re-run the validation,
   - and only then present the final module.
8. Briefly report the validation scenario and outcome in the final response.
9. Persist the smoke-validation artifacts in the workspace.
   - Save the smoke script used for validation.
   - Save a short markdown or text report with the validation scenario and outcome.
   - Prefer a deterministic location such as:
     - `tests/smoke/<model_name>_smoke.py`
     - `tests/smoke/<model_name>_smoke_report.md`
   - If tabular outputs are produced, save them under:
     - `tests/smoke/artifacts/`

PyxCybSim conventions that must be preserved
--------------------------------------------
- Use a frozen dataclass for model parameters.
- Keep `nominal_params()` as the nominal factory.
- Keep top-level builder functions picklable.
- For LTI models, return `LinMatrices` from the builder and expose `make_model(...) -> LinModel`.
- For NL models, return `(rhs_user, meta)` from `build_rhs(...)` and expose `make_model(...) -> NonLinModel`.
- If a hybrid representation is requested, expose:
  - `build_hybrid(...) -> tuple[LinMatrices, NonlinearTerm]`
  - `make_model_hybrid(...) -> HybridLinNLModel`
- Build matrices and RHS logic in **amount coordinates**.
- Keep numerical kernels float-only inside builders/RHS functions.
- Preserve explicit metadata in `meta`, especially:
  - `model`
  - `variant` when applicable
  - `t_unit`
  - `A_unit`
  - `u_unit`
  - `V_unit` when applicable
  - `state_names`
  - `input_names`
- Never silently reinterpret units or naming semantics.
- Prefer minimal, inspectable helper functions over hidden abstraction.

Model-template guardrails
-------------------------
- When the template uses an undefined-parameter sentinel such as `UNSET`, preserve that convention.
- Required scientific parameters must stay visibly undefined until the user or the prompt supplies a value.
- Do not silently replace `UNSET` with arbitrary placeholders.
- For LTI builders, check the final matrix realization with `is_hurwitz(...)` when that is part of the referenced template style.
- Treat `Kext` as a generic extension, not only as a depot extension:
  it may add a depot, additional tissues/compartments, or both.

LTI-specific requirements
-------------------------
- Keep `K` and `B` as plain float arrays.
- If the model has core/extended realizations, store the core realization under `meta["core"]`
  using the conventions expected by `LinSystem.core()`.
- If useful observables exist, store them in `meta["Cs"]` and, when relevant, in `meta["core"]["Cs"]`.
- If the extension changes the input semantics (for example central input vs depot input),
  make that explicit in `input_names_*` and in the builder docstring.
- If the model is mammillary, keep the core structure mammillary unless the user explicitly asks otherwise.
- If the model is PBPK flow-limited, keep the amount-coordinate derivation explicit.

NL / hybrid-specific requirements
---------------------------------
- `rhs_user(A, t, u_t)` must consume float magnitudes in canonical units.
- Precompute converted parameter magnitudes before defining the inner RHS whenever possible.
- Validate state dimension explicitly inside the RHS or additive non-linear term.
- If a hybrid representation is added, keep only the genuinely additive non-linear term in `g(A,t,u)`.
- Do not invent a hybrid decomposition unless the user asked for it or the reference sources clearly support it.

Output policy
-------------
- Produce one coherent `.py` module.
- Keep the file ready to save under the project tree.
- Do not emit notebook cells.
- Do not introduce unrelated refactors.
- Include the result of the mandatory 24 h smoke validation in the final response.
- If some scientific or structural choice is underdetermined, stop and state the missing assumption instead of guessing.
- The final response must include the exact paths of the saved smoke-validation artifacts.

Suggested output structure
--------------------------
1. Short design summary:
   - model type,
   - intended public API,
   - key assumptions.
2. Full Python module.
3. Short note on where tests should be added.

---

## Validation selection

Choose validation from the artifact and task scope, not from the workflow name alone.

- Python module/source changes: prefer `conda run -n om_env python tools/agent/env_check.py` plus focused `conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <focused-test-path-or-package>`.
- Notebook creation, editing, or repair: use `conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace`; use `inspect_notebook.py` first when diagnosing stale outputs or failures.
- R/PKNCA work: run `conda run -n om_env python tools/agent/preflight_runtime.py r pknca` before R-dependent validation.
- Modelica/FMU work: run `conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu` before FMU/OpenModelica-dependent validation.
- Prompt, guide, or documentation-only changes: static inspection is sufficient unless executable code or notebooks changed.

Report commands attempted, exit status, log paths when available, final status, and any blocker. Do not claim validation success when validation was blocked.
