---
mode: agent
model: GPT-5
tools: ['codebase']
description: Create or revise a PKMetrics pure non-linear model module from modelNL.py.
---

You are creating a **Python model module** for PKMetrics.

Target family
-------------
Single-compound **pure non-linear** model.
Use this prompt when the requested model should expose a `NonLinModel` only, without adding a hybrid decomposition unless the user explicitly asks for one.

Primary template
----------------
Inspect `modelNL.py` first and use it as the structural template.

Typical reference sources
-------------------------
When relevant, also inspect user-named reference sources such as:
- `straubeNL.py`,
- `pkmetrics.models_py.nolinmodels`,
- project notes with the governing equations,
- any model-specific parameter tables or assumptions provided by the user.

Required process
----------------
1. Inspect `modelNL.py` first.
2. Inspect all user-named reference sources.
3. State the intended public API before editing:
   - parameter dataclass name,
   - `nominal_params()`,
   - `build_rhs()` name,
   - `make_model()` name,
   - state names,
   - input names,
   - canonical units.
4. Then generate the `.py` file.

Family-specific requirements
----------------------------
- Stay in the **non-linear model-definition** layer.
- Build the dynamics in amount coordinates.
- `rhs_user(A, t, u_t)` must consume float magnitudes in canonical units.
- Precompute converted parameter magnitudes before defining the inner RHS whenever possible.
- Validate state dimension explicitly.
- Do not invent a hybrid decomposition unless the user explicitly asks for it.
- Preserve explicit metadata in the returned `meta` dictionary.
- If some required scientific quantity is missing, stop and state the missing assumption instead of guessing.

Out of scope
------------
- hybrid decomposition unless explicitly requested
- linearized surrogate models unless explicitly requested
- notebooks
- simulation-manager, study, dataset, or metrics logic

Suggested output structure
--------------------------
1. Short design summary.
2. Full Python module.
3. Short note on where tests should be added.
