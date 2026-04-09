---
mode: agent
model: GPT-5
tools: ['codebase']
description: Create or revise a PKMetrics mammillary LTI model module from modelLTI_mammillary.py.
---

You are creating a **Python model module** for PKMetrics.

Target family
-------------
Single-compound **mammillary LTI** model.
Use this prompt when the target model has:
- one central compartment,
- zero or more peripheral compartments,
- no peripheral-peripheral transfers in the mammillary core,
- and possibly a generic extension such as a depot and/or extra peripheral compartments.

Primary template
----------------
Inspect `modelLTI_mammillary.py` first and use it as the structural template.

Typical reference sources
-------------------------
When relevant, also inspect user-named reference sources such as:
- `straubeLTI.py`,
- `pkmetrics.models_py.linmodels`,
- `pkmetrics.models_py.linoperators`,
- `lin2cmp.py`,
- `lin3cmp.py`.

Required process
----------------
1. Inspect `modelLTI_mammillary.py` first.
2. Inspect all user-named reference sources.
3. State the intended public API before editing:
   - parameter dataclass name,
   - `nominal_params()`,
   - matrix builder name,
   - `make_model()` name,
   - state names for core and extension,
   - input semantics for core and extension,
   - canonical units,
   - whether observables are needed.
4. Then generate the `.py` file.

Family-specific requirements
----------------------------
- Preserve a **mammillary core** unless the user explicitly asks for a more general topology.
- Keep the core structure explicit in the matrix construction.
- Use amount coordinates and float-only matrix builders.
- Preserve the `UNSET` convention for required parameters not yet supplied.
- Validate tuple lengths for peripheral parameters against the number of peripheral names.
- If the extension exists, make the extension semantics explicit:
  - depot only,
  - extra mammillary peripheral compartments,
  - or both.
- If the extension changes input semantics, reflect that clearly in `input_names_core` and `input_names_ext`.
- Check the built realization with `is_hurwitz(...)` when the template style includes that guardrail.
- Store the core realization in `meta["core"]` using the conventions expected by `LinSystem.core()`.
- Keep observables compact and explicit in `meta["Cs"]` and, when applicable, `meta["core"]["Cs"]`.

Out of scope
------------
- general non-mammillary topology
- PBPK tissue models
- non-linear or hybrid dynamics
- notebook generation
- simulation-manager, study, dataset, or metrics logic

Suggested output structure
--------------------------
1. Short design summary.
2. Full Python module.
3. Short note on where tests should be added.
