---
mode: agent
tools: ['codebase']
description: Create or revise a PyxCybSim pure non-linear model module from modelNL.py.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/create-model-nl.prompt.md`.
- Short reference alias: `/create-model-nl`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/create-model-nl.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.


You are creating a **Python model module** for PyxCybSim.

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
- `core.models_py.nolinmodels`,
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
