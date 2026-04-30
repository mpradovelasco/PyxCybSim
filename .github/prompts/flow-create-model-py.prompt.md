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

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.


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

## PyxCybSim execution constraints

- Start by identifying the affected architectural layer: foundations, domain model, scenario inputs, scenario execution, datasets/export, metrics, R/Modelica integration, tests, docs, or infrastructure.
- Inspect the referenced files before editing. Treat user-provided files and project sources as authoritative.
- Preserve separation between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve public APIs, import paths, units, dimensions, and numerical behavior unless the user explicitly requests a change.
- Use minimal coherent diffs. Do not reformat or refactor unrelated files.
- For Python code, prefer explicit contracts, top-level picklable functions when multiprocessing may apply, type hints where useful, concise technical docstrings, and deterministic behavior.
- When adding or changing behavior, add or update the smallest relevant tests and state the exact validation command.
- If evidence is insufficient, stop and state exactly what is missing instead of inventing implementation details.
---

## Mandatory execution validation before completion

For Python module creation, extension, or review tasks that change code, do not finish after static edits only.
Before reporting completion:

1. Run the narrowest relevant validation first:
   - import/smoke check for the edited module;
   - focused pytest path covering the changed behavior;
   - broader sandbox test subset when the change affects shared contracts.
2. If a test or import fails, debug it in-place using the smallest coherent correction.
3. Re-run the failing validation after each fix, then run the relevant focused validation again.
4. Preserve public APIs, units, dimensions, numerical behavior, and deterministic execution unless the user explicitly requested a change.
5. If validation is blocked by environment limitations, missing dependencies, missing data, permissions, or unavailable services, report the exact blocker, the attempted command, and the minimal user action required. Do not claim the code is validated.

Preferred command pattern from the repository root:

```powershell
conda run -n om_env python -c "import sys; print(sys.executable)"
conda run -n om_env python -m pytest <focused-test-path> -vv -s --tb=short -x --basetemp=.pytest_tmp
```

Final response must include:
- files changed;
- validation commands run;
- errors found and fixes applied;
- final validation status;
- remaining limitations, if any.

