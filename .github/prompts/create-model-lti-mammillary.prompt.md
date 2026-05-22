---
mode: agent
tools: ['codebase']
description: Create or revise a PyxCybSim mammillary LTI model module from modelLTI_mammillary.py.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/create-model-lti-mammillary.prompt.md`.
- Short reference alias: `/create-model-lti-mammillary`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/create-model-lti-mammillary.prompt.md`.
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
- `core.models_py.linmodels`,
- `core.models_py.linoperators`,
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
