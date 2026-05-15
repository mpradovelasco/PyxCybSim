# Copilot instructions for PyxCybSim

## Project style

- Prefer clear, modular, scalable designs over quick fixes.
- Preserve separation of concerns between:
  - model definition
  - numerical execution
  - experiment/scenario orchestration
  - metrics and datasets
- Avoid introducing hidden coupling between scientific logic and tooling utilities.
- Keep solutions explicit and easy to inspect.

## Python guidelines

- Write production-quality Python.
- Prefer readable, well-factored code with small functions.
- Preserve compatibility with the existing project structure and naming conventions.
- Avoid unnecessary dependencies.
- Use type hints where reasonable.
- Keep docstrings concise and technical.
- Do not silently change units semantics or model conventions.

## Scientific/modeling guidelines

- Be careful with units, dimensions, and numerical assumptions.
- Do not invent pharmacokinetic or systems-modeling assumptions.
- When modifying simulation or metrics code, preserve current API contracts unless explicitly requested.
- Prefer incremental changes over broad refactors.

## Model-module generation policy

- When asked to create or revise a model `.py` file, stay in the model-definition layer unless the user explicitly requests broader changes.
- Inspect the referenced template and all user-named source modules before proposing edits.
- Preserve the public PyxCybSim construction pattern for the requested model class:
  - LTI: parameter dataclass + `nominal_params()` + top-level matrix builder + `make_model()`
  - NL: parameter dataclass + `nominal_params()` + `build_rhs()` + `make_model()`
  - Hybrid when requested: `build_hybrid()` + `make_model_hybrid()`
- Keep top-level builder functions picklable for multiprocessing.
- Keep numerical kernels float-only inside matrix builders, RHS functions, and additive non-linear terms.
- Preserve explicit model metadata in `meta`, especially units, state names, input names, and `variant` when applicable.
- For LTI models with core/extended realizations, preserve the `meta["core"]` schema expected by `LinSystem.core()`.
- Do not move orchestration, study, dataset, or metrics concerns into model modules.

## Reference-source policy for models

- When a task names one or more reference model files, inspect them first and use them as the primary structural reference.
- Reuse project-compatible imports, naming patterns, builder signatures, and metadata conventions from the referenced modules when appropriate.
- Do not copy large source blocks verbatim when a shorter and clearer implementation is sufficient.
- If the reference sources are structurally inconsistent, surface the inconsistency explicitly before generating the final module.

## Notebooks

- Generate notebooks only when explicitly useful.
- Prefer notebooks that:
  - are executable top to bottom
  - contain short markdown explanations
  - keep code cells focused
  - avoid unnecessary duplication
- For PyxCybSim notebooks, prefer examples that can later be migrated into reusable Python modules.

## Notebook evolution policy

- Treat notebook development as incremental unless the user explicitly requests a full rewrite.
- Before extending a notebook, inspect its current structure and identify the insertion points for new cells.
- Preserve naming, imports, helper functions, and narrative established by the existing cells unless they are clearly inconsistent.
- Prefer appending focused new sections over rewriting earlier sections.
- Avoid duplicating setup, imports, or utility code across distant cells.
- Keep the notebook executable top to bottom after every modification step.
- When adding a new analysis layer, maintain consistency with previous cells and state any new assumptions explicitly.

## Tutorial-reference policy

- When a task names a tutorial notebook, inspect that notebook first and use it as the primary structural reference.
- Reuse project-compatible imports, naming patterns, and coding idioms from the referenced tutorial when appropriate.
- Do not copy large tutorial blocks verbatim when a shorter and clearer notebook cell is sufficient.
- If a referenced tutorial notebook is not found, state that explicitly and proceed conservatively.

## Prompt composition policy

- Treat prompt composition as layered:
  - model prompt sets the scientific model context
  - workflow prompt sets the working layer or review mode
  - overlay prompt refines the intent without changing the chosen workflow layer
  - action prompt controls whether to create, extend, or refactor notebook cells
- Do not silently switch workflow layers when several prompt files are active.
- When prompts are combined, preserve the workflow layer unless the user explicitly requests a change.
- If a review workflow is active, diagnose across all relevant layers before proposing edits.

## Cross-layer notebook review policy

- Some notebook reviews necessarily span multiple layers.
- For failing notebooks or notebooks with scientifically suspicious results, inspect the whole notebook first and build a short map of the layers involved.
- Distinguish clearly between:
  - computational errors
  - API or orchestration errors
  - units or dimension errors
  - scientific or physiological plausibility issues
  - presentation or interpretation artifacts
- When fixing a notebook review issue, apply the smallest coherent set of edits across the affected cells.
- Preserve valid parts of the notebook and avoid broad rewrites unless explicitly requested.


## Artifact state and validation authority policy

<!-- pyxcybsim-artifact-state-v1 -->

- Treat files on disk as the authoritative project state. Do not rely on transient IDE buffers, live notebook kernels, interactive terminals, or partially rendered editor views as proof that a change is complete.
- Before editing files that may be open in VS Code, prefer reading the current file from disk and assume the user may need to close or revert any stale editor buffer. Do not instruct the user to overwrite external changes unless explicitly intended.
- Do not mix validation sources. A task is validated only by the requested command, test, export, or file check completing successfully against the saved files on disk.
- If a validation command fails, stop and report the exact command, exit status, and error. Do not infer success from objects that still exist in an interactive kernel or from a previous successful run.
- If diagnostics are needed, prefer temporary external scripts under `notes/session-compress/` or another clearly temporary project-local path. Delete them after use unless they are intentionally kept as reproducibility artifacts.
- Do not insert temporary diagnostic cells, debug print blocks, or exploratory code into notebooks or production modules unless the user explicitly requests that they remain in the artifact.
- Do not convert environment failures into project-code changes. First distinguish whether the failure is due to missing packages, shell activation, R/Modelica/FMUs, permissions, stale outputs, or project logic.

## Notebook execution and output hygiene policy

<!-- pyxcybsim-notebook-execution-v1 -->

- For notebook edits, the `.ipynb` file on disk is the source of truth. Do not use the live VS Code notebook kernel state as final validation.
- Before asking the model to inspect or continue work on a large executed notebook, clear outputs to avoid excessive inline PNG/table context unless the outputs themselves are the target of review.
- Prefer:

  ```powershell
  conda run -n om_env python -m jupyter nbconvert --ClearOutputPreprocessor.enabled=True --inplace path	o
otebook.ipynb
  ```

  or the equivalent active-environment command.
- Patch notebooks without relying on existing outputs. Then execute once from the repository root using `nbconvert --execute --inplace` when full execution is requested.
- Full notebook validation means that the saved notebook executes top-to-bottom with exit code 0 using the stated command. Interactive cell execution in VS Code is not a substitute for full validation unless the user explicitly asks for exploratory work only.
- If `nbconvert` fails, report the failing cell and exact traceback. Do not continue by running later cells interactively and do not claim the notebook is fully executed.
- If retrying after a failure, clear outputs first when large figures are present, then rerun from a clean disk state. Avoid repeatedly reloading an executed notebook with many inline images into the agent context.
- For post-run summaries, use a temporary external extraction script that reads the saved notebook or exported tables. Do not add a temporary summary cell to the notebook unless that summary is intended to remain part of the scientific artifact.
- When a notebook depends on an external runtime such as R/PKNCA, run a small preflight check before the full notebook execution if the task is likely to fail late due to that runtime.

## Testing and formatting

- Prefer changes that remain compatible with existing Ruff and pytest workflows.
- When adding logic, suggest where tests should be added.
- Do not reformat unrelated files.

## Pytest marker policy for agents

- Before running tests, inspect the available pytest markers in `pyproject.toml` and choose the narrowest marker expression compatible with the change.
- For generic sandbox or agent environments, prefer `python -m pytest -m "sandbox and not slow"` as the default validation command.
- When the change spans several pure-Python layers but does not require external tools, use `python -m pytest -m "sandbox and integration and not slow"` or combine it with targeted test paths.
- Do not run `r`, `modelica`, or `llm` marked tests unless the required external runtime is explicitly available and relevant to the task. These markers may require R/PKNCA, OpenModelica/OMPython/FMPy/FMU artifacts, or local/remote LLM endpoints.
- For focused edits, prefer targeted commands such as `python -m pytest tests/test_input_compiler_and_state_jumps.py -m sandbox` before broader suites.
- If a test is newly added, mark it explicitly according to its true runtime requirements: `sandbox`, `r`, `modelica`, `llm`, `slow`, `notebook`, and/or `integration`. Do not mark an externally dependent test as `sandbox`.


## Conda execution policy for agents

<!-- pyxcybsim-conda-execution-v1 -->

- The project Conda environment is `om_env`. Do not assume the default Python interpreter is correct.
- Prefer commands that explicitly target `om_env`. In non-interactive agent shells, use `conda run -n om_env ...` when available.
- On Windows or when `conda run` is unavailable in the current shell, `conda activate om_env; python -m ...` is acceptable only after verifying `sys.executable` points to the intended environment.
- Before running a broad validation command, verify the interpreter with:

  ```powershell
  conda run -n om_env python -c "import sys; print(sys.executable)"
  ```

  or, after interactive activation:

  ```powershell
  python -c "import sys; print(sys.executable)"
  ```

- Run pytest from the repository root only. Do not run pytest from the user profile directory or any parent directory that may cause collection of `AppData`, temporary Internet files, or unrelated folders.
- Use `python -m pytest`, not bare `pytest`, so the selected interpreter controls the pytest installation.
- On Windows, prefer a repository-local pytest temporary directory to avoid user-temp permission issues:

  ```powershell
  conda run -n om_env python -m pytest tests core\llm\tests -m "sandbox and not slow" -vv -s --tb=short -x --basetemp=.pytest_tmp
  ```

- For focused validation, combine the target test path with the marker and the same local basetemp pattern.
- If the selected interpreter lacks required packages such as `pytest`, `ruff`, or `numpy`, stop and report the environment mismatch. Do not install dependencies unless the user explicitly asks.
- If a command requires filesystem, execution, or shell permission approval, request that approval explicitly and explain why it is needed.


## External-runtime preflight policy

<!-- pyxcybsim-external-runtime-preflight-v1 -->

- For tasks involving optional external runtimes, run a narrow preflight before broad execution when that runtime is load-bearing.
- External runtimes include, at minimum: R/PKNCA, rpy2, OpenModelica/OMPython, FMU/FMPy, Jupyter kernels, local LLM servers, and remote API-backed services.
- Use the same interpreter and shell path that will be used by the real validation command. For example, an R/PKNCA notebook executed with `conda run -n om_env` must preflight R/PKNCA from `conda run -n om_env`, not from a different interactive VS Code kernel.
- If a preflight fails, stop before running expensive downstream work. Report the exact failing import, command, package, or executable and the minimum user action needed.
- Do not bypass, stub, or weaken runtime-dependent branches such as PKNCA, Modelica, or FMU workflows unless the user explicitly requests a fallback mode.
- If an external runtime works in an interactive editor but fails in terminal validation, treat it as an environment mismatch. Do not claim the artifact is reproducibly validated until the terminal command succeeds or the limitation is explicitly documented.

## Context-window and session handoff policy

<!-- pyxcybsim-context-handoff-v1 -->

- Monitor context usage during long agent tasks. When the task involves multiple modules, iterative debugging, or more than ~10–15 exchanges, assume the context limit may be approaching and proactively create a handoff note, stop implementation work and create a handoff note before continuing.
- Save the handoff note under `notes/session-compress/` using a descriptive, versioned Markdown filename. Never overwrite an existing handoff note.
- The handoff note must include: task goal, architectural layers touched, files inspected, files modified, current tests and validation status, exact working commands, command/environment pitfalls, unresolved failures, missing sources, assumptions, and the next recommended step.
- After writing the note, tell the user to start a new session and to use the continuation prompt file:

  `.github/prompts/session-handoff-continue.prompt.md`

- Do not continue substantive implementation after the context-limit handoff unless the user explicitly instructs you to proceed in the same session.

## Required-source and blocked-action policy

<!-- pyxcybsim-required-source-v1 -->

- If the task cites a document, knowledge source, prompt file, notebook, module, paper, PDF, or dataset that is not available at the expected path, stop and ask the user to provide it. Do not silently approximate from memory or from unrelated sources.
- If a cited source is scientifically load-bearing, such as `CybSimPKMetrics.pdf` for metrics work, do not implement final mathematical behavior until the source has been inspected.
- If an important validation, command, file edit, import, or test cannot be executed, stop and report the blocked action, the exact error, and the minimum information or permission needed to continue.
- Distinguish clearly between: environment problems, stale tests, production-code regressions, missing sources, and permission limitations.
- Do not convert environment failures into code changes unless the failure is reproducibly caused by project code.

## Communication

- Be concise, technical, and explicit.
- When uncertain, state assumptions clearly.
- Prefer actionable next steps over generic explanations.

## Execution policy for Copilot

- Before proposing edits, identify the affected architectural layer(s).
- For changes in simulation code, explicitly state:
  - preserved API contracts
  - unit assumptions
  - numerical assumptions
- Prefer minimal diffs.
- When modifying behavior, also suggest corresponding pytest coverage.
- Do not edit unrelated files.
- Do not introduce broad renaming or structural refactors unless explicitly requested.
- When uncertainty exists, stop and surface assumptions instead of guessing.

## Project-specific safeguards

- In PyxCybSim, preserve the separation between:
  - reusable model templates
  - realized systems
  - simulation specifications
  - execution engines
  - exported datasets and metrics
- Never silently convert or reinterpret time, amount, or input units.
- Do not merge orchestration concerns into model definitions.
- In notebooks, prefer examples that can later migrate into reusable modules.

## LTI-template conventions

- When a model template uses an explicit sentinel such as `UNSET`, preserve it for required parameters that still lack scientific values.
- Do not silently replace undefined required physiological or PK parameters with arbitrary defaults.
- For LTI templates, check the built realization with `is_hurwitz(...)` when the template or reference module uses that stability guardrail.
- Treat `Kext` as a generic extension concept:
  - often it adds a depot,
  - but it may instead add extra tissues or compartments,
  - or combine several extensions.
- When a model is explicitly mammillary, preserve the mammillary core structure unless the user requests a more general topology.
- When a model is explicitly PBPK flow-limited, keep the amount-coordinate derivation visible and preserve the interpretation of perfusion, partition, free fraction, and intrinsic clearance.

## Reference-source policy for model templates

- If the user asks for a model based on a specific template file such as `modelLTI_mammillary.py` or `modelLTI_pbpk_flt.py`, follow that template more closely than generic examples.
- Reuse the undefined-parameter convention, stability checks, and extension semantics of the chosen template unless the user explicitly overrides them.

## Session persistence rule

When a prompt contains a `Persistence (MANDATORY)` section:

- Always create the file
- Always respect the requested path pattern
- Always derive the filename from the actual task content
- Never skip file creation
- Never overwrite an existing session note; create a versioned name instead
- Report the exact saved path at the end


## Prompt file resolution policy

<!-- pyxcybsim-prompt-file-resolution-v1 -->

Reusable prompt files are stored in `.github/prompts/` and use the naming convention `<name>.prompt.md`.

When the user references a prompt by short slash-style name, resolve it explicitly as follows:

- `/module-create-python` -> `.github/prompts/module-create-python.prompt.md`
- `/module-review-python` -> `.github/prompts/module-review-python.prompt.md`
- `/module-extend-python` -> `.github/prompts/module-extend-python.prompt.md`
- `/session-handoff-continue` -> `.github/prompts/session-handoff-continue.prompt.md`

This rule applies generally: `/<name>` means `.github/prompts/<name>.prompt.md`.

Before applying a reusable prompt, read the target prompt file fully and combine it with this file as the base project instruction layer. If the referenced prompt file does not exist exactly at the resolved path, state that explicitly before proceeding instead of silently falling back to generic behavior.

## General Python module lifecycle policy

Use the module lifecycle prompts when the task is not notebook-only:

- `/module-create-python` for a new reusable Python module.
- `/module-review-python` for audit, diagnosis, review, or bounded critique.
- `/module-extend-python` for adding capability to an existing module while preserving behavior.

For module work, always identify the architectural layer first and preserve the corresponding boundary:

- foundations: units, public facade, generic model infrastructure, low-level utilities;
- domain models: model-specific parameters, builders, states, inputs, metadata;
- scenario inputs: dose events, preprocessing, input compilation, grouping;
- scenario execution: engines, runners, sweeps, study API;
- datasets/export: long tables, NONMEM, PKNCA, export helpers;
- metrics: mathematical definitions and numerical implementations;
- integration: R, PKNCA, Modelica, FMU, local LLM helpers;
- tests: contract and regression coverage.

Module creation, review, and extension must be design-first. Before editing, state responsibility, non-responsibilities, public API, dependency path, unit/dimension assumptions, tests, and validation commands.
