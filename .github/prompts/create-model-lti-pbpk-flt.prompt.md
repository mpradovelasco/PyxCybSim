---
mode: agent
tools: ['codebase']
description: Create or revise a PyxCybSim single-compound PBPK LTI FLT model from modelLTI_pbpk_flt.py.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/create-model-lti-pbpk-flt.prompt.md`.
- Short reference alias: `/create-model-lti-pbpk-flt`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/create-model-lti-pbpk-flt.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.
- Use canonical `tools/agent/` scripts for validation when applicable.


You are creating a **Python model module** for PyxCybSim.

Target family
-------------
Single-compound **PBPK LTI** model with **flow-limited tissues (FLT)**.
Use this prompt when the target model should be linear in amount coordinates and parameterized by tissue physiology.

Primary template
----------------
Inspect `modelLTI_pbpk_flt.py` first and use it as the structural template.

Typical reference sources
-------------------------
When relevant, also inspect user-named reference sources such as:
- PBPK or tissue-based model files under `PyxCybSim/models_py/models/`,
- `core.models_py.linmodels`,
- `core.models_py.linoperators`,
- any project notes or equations explicitly attached by the user.

Default physiological parameterization expected by this family
--------------------------------------------------------------
For each flow-limited tissue, prefer the following explicit parameters when available:
- tissue volume `V_tissue[i]`,
- perfusion flow `Q_tissue[i]`,
- free fraction `fu` or family-specific free-fraction convention,
- tissue/venous partition coefficient `Kp_tissue_to_venous[i]`,
- intrinsic clearance `CLint_tissue[i]`.

Required process
----------------
1. Inspect `modelLTI_pbpk_flt.py` first.
2. Inspect all user-named reference sources.
3. State the intended public API before editing:
   - parameter dataclass name,
   - `nominal_params()`,
   - matrix builder name,
   - `make_model()` name,
   - core and extension state names,
   - core and extension input names,
   - canonical units,
   - whether depot and/or extra tissues are needed.
4. Then generate the `.py` file.

Family-specific requirements
----------------------------
- Keep the PBPK derivation visible in amount coordinates.
- Make the venous/central state and all tissue states explicit.
- Keep tissue arrays aligned by index and validate lengths carefully.
- Preserve the `UNSET` convention for required physiological parameters not yet supplied.
- Treat `n` as determined by tuple lengths; do not hard-code a fixed number of tissues unless the user explicitly requests it.
- If the extension exists, treat it generically:
  - extra FLT tissues,
  - depot,
  - or both.
- Make the meaning of `fu`, `Kp`, perfusion, and `CLint` explicit in the code and docstrings.
- Check the built realization with `is_hurwitz(...)` when the template style includes that guardrail.
- Store the core realization in `meta["core"]`.
- Keep observables and tissue names explicit in metadata.

Out of scope
------------
- permeability-limited or nonlinear PBPK unless the user explicitly requests it
- multi-compound or binding-mediated systems unless explicitly requested
- notebooks
- simulation-manager, dataset, study, or metrics logic

Suggested output structure
--------------------------
1. Short design summary.
2. Full Python module.
3. Short note on where tests should be added.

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

For Python module creation, extension, or review tasks that change code, do not finish after static edits only.
Use canonical tools from the repository root:

```powershell
conda run -n om_env python tools/agent/env_check.py
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <focused-test-path-or-package>
```

Rules:
1. Run the narrowest relevant validation first: import/smoke check if no focused test exists, then `tools/agent/run_tests.py --scope sandbox --paths ...` for the focused test path or affected package.
2. Broaden only when justified by the change:
   - pure cross-layer Python changes: `tools/agent/run_tests.py --scope sandbox-integration --paths ...`
   - R/PKNCA changes: `tools/agent/preflight_runtime.py r pknca` followed by `tools/agent/run_tests.py --scope r --paths ...`
   - Modelica/FMU changes: `tools/agent/preflight_runtime.py modelica fmu` followed by `tools/agent/run_tests.py --scope modelica --paths ...`
   - LLM-local changes: `tools/agent/preflight_runtime.py llm` followed by `tools/agent/run_tests.py --scope llm --paths ...`
3. If a test or import fails, debug using the smallest coherent correction and rerun the failing focused validation before broadening.
4. Preserve public APIs, units, dimensions, numerical behavior, and deterministic execution unless the user explicitly requested a change.
5. If validation is blocked, report the exact blocker, command, exit status, and log path. Do not claim validation success.

Final response must include:
- files changed;
- canonical command(s) run;
- log path(s) and exit status;
- errors found and fixes applied;
- final validation status;
- remaining limitations, if any.
