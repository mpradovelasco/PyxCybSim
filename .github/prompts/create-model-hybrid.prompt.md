---
mode: agent
model: GPT-5
tools: ['codebase']
description: Create or revise a PKMetrics non-linear model module with hybrid decomposition from modelNL.py.
---

You are creating a **Python model module** for PKMetrics.

Target family
-------------
Single-compound **non-linear model with hybrid representation**.
Use this prompt when the requested model should expose:
- a full `NonLinModel`, and
- a compatible `HybridLinNLModel` with a linear part plus an additive non-linear term.

Primary template
----------------
Inspect `modelNL.py` first and use it as the structural template.

Typical reference sources
-------------------------
When relevant, also inspect user-named reference sources such as:
- `straubeNL.py`,
- `pkmetrics.models_py.nolinmodels`,
- `pkmetrics.models_py.hybridmodels`,
- `simulation_manager_split.py`,
- any user-supplied equations or reference notes.

Required process
----------------
1. Inspect `modelNL.py` first.
2. Inspect all user-named reference sources.
3. State the intended public API before editing:
   - parameter dataclass name,
   - `nominal_params()`,
   - `build_rhs()` name,
   - `make_model()` name,
   - `build_hybrid()` name,
   - `make_model_hybrid()` name,
   - state names,
   - pure NL input names,
   - hybrid input names,
   - canonical units.
4. Then generate the `.py` file.

Family-specific requirements
----------------------------
- Keep the full non-linear reference model and the hybrid decomposition structurally consistent.
- Build all dynamics in amount coordinates.
- `rhs_user(A, t, u_t)` must consume float magnitudes in canonical units.
- Keep only the genuinely additive non-linear term in `g(A, t, u)`.
- Do not move linear terms into `g` when they belong in `K` or `B`.
- If the hybrid input vector differs from the pure non-linear one, make that explicit in metadata and naming.
- Precompute converted parameter magnitudes before defining the inner kernels whenever possible.
- Validate state dimension explicitly.
- Preserve explicit metadata in both the pure NL and hybrid representations.

Out of scope
------------
- notebooks
- changes to split-engine implementation
- dataset, study, runner, or metrics code
- speculative decompositions not supported by the supplied equations

Suggested output structure
--------------------------
1. Short design summary.
2. Full Python module.
3. Short note on where tests should be added.
