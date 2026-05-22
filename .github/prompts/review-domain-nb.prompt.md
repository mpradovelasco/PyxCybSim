---
description: Cross-layer workflow prompt for reviewing notebooks whose computation runs but results look physiologically or pharmacokinetically wrong.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/review-domain-nb.prompt.md`.
- Short reference alias: `/review-domain-nb`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/review-domain-nb.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.
- Use canonical `tools/agent/` scripts for validation when applicable.


Use this workflow when a notebook executes computationally but the results do not look plausible from the physiological, pharmacokinetic, or modeling-expert point of view.

This is a cross-layer expert-sanity workflow.
Do not assume a single layer.
The source may lie in one or more of these layers:
- model assumptions or parameters
- system realization and coordinate conventions
- units and time scales
- simulation setup
- orchestration and scenario definition
- event semantics
- dataset interpretation
- metric definitions or plotting/interpretation choices

Review protocol:
1. Inspect the whole notebook and build a short layer map.
2. Identify where the suspicious result first becomes visible.
3. Trace upstream scientific assumptions and transformations across cells.
4. Distinguish clearly between:
   - computational correctness
   - modeling assumptions
   - physiological or PK plausibility
   - interpretation or plotting artifacts
5. Propose the smallest set of notebook changes needed to make the analysis scientifically more defensible.
6. Preserve workflow structure unless it contributes directly to the issue.

If the user provides an external behavior note, guideline, or expert reference in the concrete prompt:
- treat it as an explicit review criterion
- compare notebook behavior against it
- state where the mismatch appears and in which layer it is likely introduced

When modifying cells:
- touch all affected cells if needed, but avoid broad rewrites
- make assumptions explicit
- suggest compact diagnostic plots or summary checks that can discriminate between competing explanations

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

For notebook-generating, notebook-editing, or notebook-fixing tasks, do not finish after static edits only.
Use the canonical notebook tool from the repository root:

```powershell
conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace
```

Rules:
1. Full top-to-bottom execution with `tools/agent/run_notebook.py` is the validation authority. Partial interactive execution is allowed only for debugging and must not be reported as full validation.
2. For read-only inspection or diagnosis, use `tools/agent/inspect_notebook.py <notebook.ipynb> --summary --errors --large-outputs` when it helps avoid loading stale or excessive notebook outputs.
3. If the notebook depends on an external runtime, run the relevant preflight before full execution:
   - R/PKNCA: `conda run -n om_env python tools/agent/preflight_runtime.py r pknca`
   - OpenModelica/FMU: `conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu`
   - Jupyter tooling: `conda run -n om_env python tools/agent/preflight_runtime.py jupyter`
4. If execution fails, inspect the failing cell and traceback, apply the smallest coherent correction, clear outputs when needed, and rerun with `tools/agent/run_notebook.py`.
5. Preserve the requested scientific scope. Do not add unrelated analyses while debugging.
6. If execution is blocked by environment limitations, missing files, unavailable kernels, R/PKNCA, OpenModelica, permissions, or excessive runtime, report the exact blocker, attempted command, exit status, and log path. Do not claim execution success.

Final response must include:
- notebook path and execution scope;
- canonical command(s) run;
- log path(s) and exit status;
- errors found and fixes applied;
- final execution status;
- remaining limitations, if any.
