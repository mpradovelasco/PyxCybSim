---
mode: agent
model: GPT-5
tools: ['codebase']
description: Create or revise a generic PKMetrics linear model module from modelLTI.py.
---

You are creating a **Python model module** for PKMetrics.

Target family
-------------
Generic **linear LTI** model for a single compound.
Use this prompt when the requested model is linear but does **not** clearly belong to a more specific family such as:
- mammillary LTI,
- PBPK flow-limited tissues,
- or a non-linear / hybrid system.

Primary template
----------------
Inspect `modelLTI.py` first and use it as the structural template.

Typical reference sources
-------------------------
When relevant, also inspect user-named reference sources such as:
- existing model modules under `pkmetrics/models_py/models/`,
- `straubeLTI.py`,
- `pkmetrics.models_py.linmodels`,
- `pkmetrics.models_py.linoperators`,
- helper modules such as `lin2cmp.py` or `lin3cmp.py`.

Required process
----------------
1. Inspect `modelLTI.py` first.
2. Inspect all user-named reference sources.
3. State the intended public API before editing:
   - parameter dataclass name,
   - `nominal_params()`,
   - matrix builder name,
   - `make_model()` name,
   - state names,
   - input names,
   - canonical units,
   - whether a core/extended split is required.
4. Then generate the `.py` file.

Family-specific requirements
----------------------------
- Stay in the **LTI model-definition** layer.
- Build dynamics in amount coordinates:

      dA/dt = K A + B u(t)

- Keep `K` and `B` as plain float arrays.
- Use `LinMatrices` and `LinModel` exactly as expected by PKMetrics.
- If the chosen template or requested design uses a core/extended split, expose the core realization in `meta["core"]`.
- If the chosen template or requested design uses observables, store them in `meta["Cs"]`.
- If required parameters are still unknown, preserve the template convention using `UNSET`.
- If the template style includes a stability guardrail, check the final realization with `is_hurwitz(...)`.
- Treat `Kext` as a generic extension concept, not only as a depot extension.

Out of scope
------------
- notebooks
- simulation-manager code
- runners, sweeps, study API
- metrics and datasets
- hidden changes to unit semantics

Suggested output structure
--------------------------
1. Short design summary.
2. Full Python module.
3. Short note on where tests should be added.
