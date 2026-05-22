---
mode: agent
tools: ['codebase']
description: Create or revise a generic PyxCybSim linear model module from modelLTI.py.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/create-model-lti.prompt.md`.
- Short reference alias: `/create-model-lti`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/create-model-lti.prompt.md`.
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
- existing model modules under `PyxCybSim/models_py/models/`,
- `straubeLTI.py`,
- `core.models_py.linmodels`,
- `core.models_py.linoperators`,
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
- Use `LinMatrices` and `LinModel` exactly as expected by PyxCybSim.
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
