---
mode: agent
model: GPT-5
tools: ['codebase']
description: Create or revise a PKMetrics Python model module from a template and reference sources.
---

You are creating a **Python module**, not a notebook.

Goal
----
Create or revise one PKMetrics model file under the model-definition layer, starting from:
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

PKMetrics conventions that must be preserved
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
- If some scientific or structural choice is underdetermined, stop and state the missing assumption instead of guessing.

Suggested output structure
--------------------------
1. Short design summary:
   - model type,
   - intended public API,
   - key assumptions.
2. Full Python module.
3. Short note on where tests should be added.
