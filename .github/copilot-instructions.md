# Copilot instructions for PyxCybSim

## Project style

- Prefer clear, modular, scalable designs over quick fixes.
- Preserve separation of concerns between:
  - declarative model and experiment specifications
  - model definition
  - system instantiation
  - numerical execution
  - experiment/scenario orchestration
  - datasets/export
  - metrics computation
  - external integrations and tooling
- Avoid introducing hidden coupling between scientific logic and tooling utilities.
- Keep solutions explicit and easy to inspect.
- Prefer incremental, bounded changes over broad rewrites unless the user explicitly requests a redesign.

## Python guidelines

- Write production-quality Python.
- Prefer readable, well-factored code with small functions.
- Preserve compatibility with the existing project structure and naming conventions.
- Avoid unnecessary dependencies.
- Use type hints where reasonable.
- Keep docstrings concise and technical.
- Do not silently change units semantics, time semantics, solver semantics, or model conventions.
- Do not reformat unrelated files.

## Scientific/modeling guidelines

- Be careful with units, dimensions, and numerical assumptions.
- Do not invent pharmacokinetic, pharmacodynamic, PBPK, or systems-modeling assumptions.
- When modifying simulation or metrics code, preserve current API contracts unless explicitly requested.
- Preserve scientific interpretability and reproducibility.
- Clearly distinguish implementation defects from scientific/modeling assumptions.

## PyxCybSim architectural layer policy

- Before proposing or applying edits, identify the affected architectural layer(s):
  - foundations: units, utilities, LTI/NL/hybrid primitives
  - declarative model specs and project-owned Python model artifacts: `models/models_py/`; reusable model/runtime infrastructure, including the specification implementation: `core/models_py/`
  - domain models: concrete hand-written or generated PK/PBPK model definitions
  - scenarios/inputs: dose events, input options, input compilation, preprocessing, grouping
  - declarative experiment specs: `.experimentspec` sources and `core/scenarios/experiment_specs/`
  - scenarios/execution: engines, runners, sweeps, study API
  - datasets/export
  - metrics and R/PKNCA integration
  - tools/agent and other developer tooling
- Respect the executable pipeline when reasoning across layers:

  ```text
  dose_events -> compiled inputs -> SimulationManager / runners -> datasets -> metrics
  ```

- Respect the declarative model pipeline:

  ```text
  .modelspec -> parser/IR -> validation -> lowering -> codegen -> generated model module -> simulation
  ```

- Respect the declarative experiment pipeline:

  ```text
  .experimentspec -> parser/IR -> validation/model binding -> lowering -> cases/execution -> datasets/metrics
  ```

- Do not move orchestration, study, dataset, or metrics concerns into model modules.
- Do not move model-definition concerns into execution engines, datasets, or experiment specifications.
- Do not convert environment failures into project-code changes.


## Declarative specification policy

- Treat `.modelspec` and `.experimentspec` files as declarative sources, not executable Python.
- For model specs, preserve declaration order, units, state/input names, observables, dimensional checks, and `K[dest, origin]`.
- For experiment specs, preserve experiment structure, model references, unit context, time grid, initial states, regimens, cohorts, arms, grids, execution policy, outputs, datasets, metrics, and metadata semantics.
- Parsing must build declarations and diagnostics only. Validation must reject invalid semantics without mutating scientific meaning. Lowering may materialize executable plans but must not rewrite source declarations silently.
- Do not edit generated model modules, lowered experiment plans, datasets, or notebooks when the source declaration, parser, validator, lowering, codegen, or model-binding layer is the root cause.
- Keep `.experimentspec` logic model-agnostic where possible: it may bind declared model contracts, but it must not define model dynamics or embed notebook-only analysis.

## Agent execution command contract

<!-- pyxcybsim-agent-tools-v1 -->

- If a canonical tool exists under `tools/agent/`, use it instead of manually composing an equivalent command.
- Run canonical tools from the repository root, using the project Conda environment `om_env` unless the user explicitly selects another environment.
- Preferred command prefix in non-interactive shells:

  ```powershell
  conda run --no-capture-output -n om_env python tools/agent/<tool>.py ...
  ```

- Do not use multiline `python -c` commands. For any reusable, multi-step, notebook-extraction, result-extraction, or validation workflow, create or reuse a repository script under `tools/agent/` and invoke it through the preferred Conda prefix.
- Single-line `python -c` is allowed only for narrow interpreter/import-origin checks or trivial diagnostics already documented in these instructions. Do not encode multiline scripts as escaped one-liners merely to avoid creating a tool script.

- If `conda run` is unavailable, activate `om_env` first and verify `sys.executable` before running any validation command.
- Do not use a live VS Code/Jupyter kernel, transient IDE state, or stale notebook outputs as final validation.
- Canonical tools write logs under `notes/agent-runs/YYYY-MM-DD/`. Treat those logs as the primary execution trace.
- If a canonical tool fails, stop and report:
  - exact command
  - exit code
  - log path
  - relevant log tail or failing cell/test
  - whether the failure is environment, stale test/API mismatch, production-code regression, missing source, or permission-related
- If `tools/agent/` is missing, report that the canonical tools are unavailable and fall back only to the equivalent explicit command. Do not silently ignore the missing tool layer.

## Long-running command watchdog policy

<!-- pyxcybsim-command-watchdog-v1 -->

This section is the single normative project definition of command-stall
handling. Other prompts and guides must reference it instead of copying a
divergent policy.

### Five-minute assessment threshold

- No command may remain silently pending for more than five minutes.
- At or before 300 seconds after launch, and at least every 300 seconds
  thereafter, an incomplete command must be assessed as one of:

  ```text
  EXPECTED_LONG_RUNNING
  PROGRESSING
  STALLED
  BLOCKED_ON_INPUT
  BLOCKED_ON_LOCK
  FAILED_WITHOUT_RETURN
  UNKNOWN
  ```

- Five minutes is a mandatory review threshold, not a universal hard timeout.
  Hard timeouts must be selected for the command class and current evidence.

### Launch contract

Before starting work reasonably expected to exceed five minutes, the agent
must state why, name an observable progress source, use a monitored execution
method, choose a bounded timeout or review interval, and place logs outside
protected source directories. Expensive command categories are not exempt from
five-minute progress inspection.

Commands not expected to exceed five minutes require active diagnosis when they
cross the threshold. Inspect, where available: the parent and child processes;
CPU activity; stdout/stderr and durable-log growth; lock files; prompts or
closed stdin; permission/token escalation; network/filesystem waits;
OpenModelica child state; and the last durable artifact produced. Then record
one action:

```text
CONTINUE_WITH_JUSTIFICATION
TERMINATE_GRACEFULLY
TERMINATE_AND_RETRY_WITH_TIMEOUT
RETRY_WITH_CORRECTED_COMMAND
SWITCH_TO_BOUNDED_ALTERNATIVE
MARK_LOCAL_BLOCKER_AND_CONTINUE_INDEPENDENT_WORK
STOP_PHASE_AS_BLOCKED
```

Interactive work must publish a concise status update when the threshold is
crossed: command purpose, whether the duration is expected, observed progress
or lack of progress, and the selected action. Do not wait for the user to ask.

### Enforceable execution

- Specialized canonical wrappers remain preferred. Their shared
  `tools/agent/_common.py::run_logged` path delegates to the monitored runner.
- For a command without a specialized wrapper, use
  `tools/agent/run_monitored.py` with an argument list, review interval, durable
  log, and any appropriate inactivity or hard timeout.
- `run_monitored` combines stdout/stderr into a streaming durable log, emits
  periodic assessments, closes stdin, preserves ordinary exit codes,
  distinguishes inactivity (125) from hard timeout (124), and terminates the
  process tree with Windows-compatible controls.
- A command that cannot expose progress through a monitored method must receive
  an explicit hard timeout before launch.
- Prose instructions cannot interrupt a tool call that has already blocked the
  agent runtime. Potentially blocking work must therefore be launched through
  a mechanism that streams/yields periodic control or enforces a timeout.

Suggested initial controls, adjusted when current evidence justifies it:

| Command class | Review | Typical hard-timeout guidance | Progress source |
|---|---:|---:|---|
| simple repository reads | 300 s | 600 s | command output or filesystem response |
| source generation | 300 s | 1,800 s | output/log and generated-file growth |
| focused unit tests | 300 s | 1,800 s | pytest/log progress |
| focused OpenModelica checks | 300 s | 3,600 s | wrapper log and OpenModelica child state |
| broad OpenModelica campaigns | 300 s | phase-specific, commonly up to 14,400 s | campaign report/log/artifact growth |
| document/PDF processing | 300 s | 3,600 s | page/batch output and log growth |

Inactivity timeouts are useful only when the command is expected to emit or
grow a durable artifact; do not infer a stall solely from silence when the
selected tool legitimately buffers all output.

### Retry and independent-progress rules

- Never rerun the same suspected-stall command unchanged without evidence of a
  transient failure. Every retry adds a control such as an explicit timeout,
  corrected quoting or cwd, reduced scope, an isolated test, redirected log,
  disabled interactive input, or stale-child termination.
- Apply `continue_independent_analysis_after_local_blocker = true`: a local
  stalled command does not halt unrelated safe analysis. A required unresolved
  gate still prevents phase success.

## Windows-first tooling policy

<!-- pyxcybsim-windows-tooling-v1 -->

- PyxCybSim is a Windows/PowerShell/Python-first project.
- Do not assume Node.js, npm, npx, Bash, sh, GNU sed/awk, POSIX shell utilities, or Unix-only path conventions are installed or available.
- For repository edits, prefer the editor/write tools provided by the agent environment. If scripted editing is needed, use PowerShell-native commands or small Python scripts executed through the canonical Conda environment.
- Do not introduce Node-based, npm-based, or JavaScript-based helper scripts for file editing, validation, notebook manipulation, prompt maintenance, documentation maintenance, or repository automation unless the user explicitly requests a Node/JavaScript workflow.
- For multi-step text transformations, prefer a temporary or reusable Python helper under `tools/agent/`, invoked from the repository root through:

  ```powershell
  conda run --no-capture-output -n om_env python tools/agent/<tool>.py ...
  ```

- For one-off PowerShell-native file operations, keep commands explicit, workspace-local, and path-checked before writing.
- If an editing mechanism is blocked by permissions, report the blocked command and switch only to a supported PowerShell or Python path inside the workspace. Do not treat the failure as a project-code problem.
- If a command fails because Node.js, npm/npx, Bash/sh, or POSIX utilities are unavailable, classify it as an unsupported-toolchain or shell-portability issue, not as a scientific/modeling failure.

## LaTeX book tooling policy

Before any substantive LaTeX book editing or compilation task, the agent must check for:

```text
.github/prompts/latex-operational-local.prompt.md
```

If it exists, read it and follow it. Do not regenerate it automatically.

If it does not exist, run/follow:

```text
.github/prompts/latex-operational-bootstrap-windows.prompt.md
```

to audit the local Windows/MiKTeX/WinEdt tooling, validate a temporary probe, and generate the non-versioned local prompt before substantive LaTeX book work.

LaTeX environment failures must not be converted into project-code changes.

## CybSim book figure policy

- A book-owned figure request is source intent; its generated manifest is observed execution evidence. Never hand-fill derived manifest state.
- Preserve author-assisted manual captures unchanged and keep technical validation independent from author review.
- Computer Use is optional. Never fabricate, reconstruct, redraw, or AI-generate GUI captures.
- Generated figures and results must not modify CybSim Modelica source or scientific semantics.
- Use `.github/prompts/flow-cybsim-book-figures.prompt.md` and `doc/cybsim_book_figure_operations.md` for the detailed workflow.


## Codex Windows sandbox and managed-escalation policy

<!-- pyxcybsim-codex-windows-sandbox-v1 -->

- Primary validated Codex configuration for native Windows work on this repository:

  ```toml
  sandbox_mode = "workspace-write"

  [windows]
  sandbox = "elevated"
  ```

- In this configuration, the normal restricted sandbox user may fail to enter the real repository path or to launch Conda directly. Errors such as `Access denied`, `Set-Location denied`, `conda.exe` denied, or `CreateProcessWithLogonW failed: 5` are permission/sandbox-operation signals, not project-code failures.
- For validation commands, environment checks, pytest, notebook execution, generated-code tools, documentation helpers, and other repository-local tooling, retry through Codex managed escalation before changing project code or recommending a different sandbox mode.
- Treat successful execution through managed escalation as valid expected operation when the command runs from the repository root, uses `om_env`, preserves `workspace-write`, and leaves `git status --short` clean.
- Do not recommend `danger-full-access`, broad ACL weakening, or global permission workarounds as routine fixes. Use the narrowest managed escalation needed for the command.
- If a command still fails after managed escalation, report the exact command, exit code, sandbox user, elevated user if shown, current working directory, and whether the failure is permissions/sandbox, Conda/environment, stale test/API mismatch, missing source, or production-code regression.

## Canonical validation matrix

Use the narrowest validation compatible with the change.

| Task type | Preferred validation |
|---|---|
| environment sanity | `conda run --no-capture-output -n om_env python tools/agent/env_check.py` |
| import-origin sanity after branch/checkout changes | `conda run --no-capture-output -n om_env python -c "<core-origin check>"`; if it fails, run `conda run --no-capture-output -n om_env python tools/agent/install_editable.py --no-deps` |
| pure Python module, narrow change | `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths <test-paths>` |
| model-spec DSL or `.modelspec` change | `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_model_spec_*.py` |
| experiment-spec DSL or `.experimentspec` change | `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_experiment_spec_*.py` |
| pure Python cross-layer change | `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox-integration --paths <test-paths>` |
| broad safe local validation | `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox` |
| notebook inspection without modification | `conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py <notebook.ipynb> --errors --large-outputs` |
| notebook portability scan | `conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py <notebook.ipynb>` |
| notebook full execution | `conda run --no-capture-output -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace` |
| notebook depending on R/PKNCA | `conda run --no-capture-output -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace --preflight r --preflight pknca` |
| R/PKNCA preflight only | `conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py r pknca` |
| Modelica/FMU preflight only | `conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu` |
| selected external tutorial/golden examples | `conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first`; for real-runtime evidence, first run `conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu`, then `conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime` |
| LLM/local provider tests | `conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py llm` before `run_tests.py --scope llm` |

Do not run external-runtime scopes (`r`, `modelica`, `llm`, `external`) unless the external runtime is relevant and available, or the user explicitly requests that validation.

## Model-module generation policy

- When asked to create or revise a model `.py` file, stay in the model-definition layer unless the user explicitly requests broader changes.
- If the module is generated from a `.modelspec`, modify the declaration or generator first unless the user explicitly asks for a generated-file patch.
- Inspect the referenced template and all user-named source modules before proposing edits.
- Preserve the public PyxCybSim construction pattern for the requested model class:
  - LTI: parameter dataclass + `nominal_params()` + top-level matrix builder + `make_model()`
  - NL: parameter dataclass + `nominal_params()` + `build_rhs()` + `make_model()`
  - Hybrid when requested: `build_hybrid()` + `make_model_hybrid()`
- Keep top-level builder functions picklable for multiprocessing.
- Keep numerical kernels float-only inside matrix builders, RHS functions, and additive non-linear terms.
- Preserve explicit model metadata in `meta`, especially units, state names, input names, and `variant` when applicable.
- For LTI models with core/extended realizations, preserve the `meta["core"]` schema expected by `LinSystem.core()`.
- Do not place route mapping, covariate population logic, notebook-specific sweep design, dataset export, or metrics code inside model modules unless the model contract already requires it.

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
  - avoid hidden dependence on previous live-kernel state
- For PyxCybSim notebooks, prefer examples that can later be migrated into reusable Python modules.

## Notebook evolution policy

- Treat notebook development as incremental unless the user explicitly requests a full rewrite.
- Before extending a notebook, inspect its current structure and identify the insertion points for new cells.
- Preserve naming, imports, helper functions, and narrative established by the existing cells unless they are clearly inconsistent.
- Prefer appending focused new sections over rewriting earlier sections.
- Avoid duplicating setup, imports, or utility code across distant cells.
- Keep the notebook executable top to bottom after every modification step.
- When adding a new analysis layer, maintain consistency with previous cells and state any new assumptions explicitly.

## Notebook execution and output hygiene policy

<!-- pyxcybsim-notebook-execution-v2 -->

- For notebook edits, the `.ipynb` file saved on disk is the source of truth.
- Do not use the live VS Code notebook kernel state as final validation.
- Before inspecting or continuing work on a large executed notebook, clear outputs if the outputs themselves are not the target of review.
- Prefer the canonical inspection tool for static review:

  ```powershell
  conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py path/to/notebook.ipynb --errors --large-outputs
  ```

- Prefer the canonical execution tool for full validation:

  ```powershell
  conda run --no-capture-output -n om_env python tools/agent/run_notebook.py path/to/notebook.ipynb --clear-first --inplace
  ```

- Full notebook validation means that the saved notebook executes top-to-bottom with exit code 0 from `tools/agent/run_notebook.py` or an explicitly documented equivalent command.
- Interactive cell execution in VS Code is acceptable only for exploratory debugging and must not be reported as full validation.
- Partial execution from a selected cell onward is debugging, not final validation.
- If notebook execution fails, report the failing cell or traceback, the exact command, exit code, and log path. Do not continue by running later cells interactively and do not claim that the notebook is fully executed.
- If retrying after a failure, clear outputs first when large figures are present, then rerun from a clean disk state.
- Avoid repeatedly reloading executed notebooks with many inline images into the agent context.
- For post-run summaries, use a temporary external extraction script that reads the saved notebook or exported tables. Do not add temporary summary cells to the notebook unless the summary is intended to remain part of the scientific artifact.
- When a notebook depends on an external runtime such as R/PKNCA, Modelica, FMU/FMPy, or local LLM services, run the relevant preflight before the full notebook execution.

## Notebook editing and shell portability policy

<!-- pyxcybsim-notebook-edit-portability-v1 -->

- Do not use `apply_patch` on `.ipynb` files. Notebook edits must be performed with a notebook-aware Python script using `nbformat` or an existing canonical helper under `tools/agent/`.
- For localized notebook edits, read the notebook from disk, identify the target cell deterministically, replace only the intended cell source, and write the notebook back preserving the notebook structure.
- Do not edit notebook JSON with textual patches unless the user explicitly requests a raw JSON patch.
- Do not assume `sh`, `bash`, POSIX shell syntax, heredocs, or Unix-only commands in notebooks or agent helper scripts on Windows.
- Prefer Python `subprocess.run([...], shell=False)` with explicit argument lists. Prefer `sys.executable` instead of bare `python` when a notebook or helper script launches Python subprocesses.
- Avoid `!sh`, `!bash`, `%%bash`, `%%sh`, `%%script bash`, `%%script sh`, `sh -c`, `bash -c`, heredocs such as `<<EOF`, and `subprocess` calls with `shell=True` unless the cell is explicitly documented as platform-specific.
- If shell execution is unavoidable on Windows, use `pwsh` explicitly and document the dependency in the notebook or helper script.
- Before full execution of a modified notebook that may contain shell commands or access repository-local files, run:

  ```powershell
  conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py path/to/notebook.ipynb
  ```

- If notebook execution fails with errors such as `'sh' is not recognized as an internal or external command`, classify it as a shell-portability failure in the notebook or helper command, not as a scientific/modeling failure.

## Notebook cwd / VS Code portability policy

<!-- pyxcybsim-notebook-cwd-portability-v1 -->

- Full notebook validation remains `tools/agent/run_notebook.py` from the repository root.
- Do not assume `Path.cwd()` is the repository root inside notebooks. VS Code may execute a notebook with `cwd` set to the notebook directory.
- For edited notebooks that access repository files, scripts, data, images, or subprocess targets, also check cwd portability before claiming the notebook is robust.
- Prefer a small explicit helper that resolves the repository root by walking upward until `pyproject.toml` is found, then build repository-relative paths from that resolved root.
- Verify path-sensitive helpers conceptually from both:
  - repository root;
  - the notebook parent directory.
- Report these cwd portability checks separately from full notebook execution.
- Avoid constructing repository paths as `Path.cwd() / "experiments" / ...` or similar unless the notebook is explicitly documented as root-cwd-only.

## Testing and formatting

- Prefer changes that remain compatible with existing Ruff and pytest workflows.
- When adding logic, suggest where tests should be added.
- Do not reformat unrelated files.
- Do not add or weaken test markers to hide an actual regression.

## Pytest marker policy for agents

<!-- pyxcybsim-pytest-agent-v2 -->

- Use `tools/agent/run_tests.py` for pytest validation whenever available.
- Before running tests manually, inspect the available pytest markers in `pyproject.toml` and choose the narrowest marker expression compatible with the change.
- For generic sandbox validation, prefer:

  ```powershell
  conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
  ```

- For focused validation, pass the relevant test path(s):

  ```powershell
  conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_input_compiler_and_state_jumps.py
  ```

- When the change spans several pure-Python layers but does not require external tools, use:

  ```powershell
  conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox-integration --paths <focused-test-paths>
  ```

- Do not run `r`, `modelica`, `llm`, or `external` scopes unless the required runtime is relevant and available.
- If running an external scope, rely on automatic or explicit preflight:

  ```powershell
  conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope r
  conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica
  conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope llm
  ```

- If a test is newly added, mark it explicitly according to its true runtime requirements: `sandbox`, `r`, `modelica`, `llm`, `slow`, `notebook`, and/or `integration`.
- Do not mark an externally dependent test as `sandbox`.
- If a sandbox test fails because a test calls an obsolete API, treat it as a stale-test/API-contract mismatch and report it explicitly. Do not silently alter production code until the intended API contract is established.

## Conda execution policy for agents

<!-- pyxcybsim-conda-execution-v2 -->

- Prefer `--no-capture-output` with `conda run` so stdout/stderr from notebooks, tests, and agent tools are streamed consistently in Windows and VS Code task terminals.
- The project Conda environment is `om_env`. Do not assume the default Python interpreter is correct.
- In non-interactive agent shells, use `conda run --no-capture-output -n om_env ...` when available.
- On Windows or when `conda run` is unavailable, `conda activate om_env; python ...` is acceptable only after verifying `sys.executable` points to the intended environment.
- Before broad validation, prefer:

  ```powershell
  conda run --no-capture-output -n om_env python tools/agent/env_check.py
  ```

- For a minimal interpreter check after manual activation, use:

  ```powershell
  python -c "import sys; print(sys.executable)"
  ```

- Run pytest and notebook execution from the repository root only.
- Use `python -m pytest` in manual fallbacks, not bare `pytest`, so the selected interpreter controls the pytest installation.
- On Windows, use a repository-local pytest temporary directory when running manual fallback commands:

  ```powershell
  conda run --no-capture-output -n om_env python -m pytest tests core\llm\tests -m "sandbox and not slow" -vv -s --tb=short --maxfail=1 --basetemp=.pytest_tmp
  ```

- If the selected interpreter lacks required packages such as `pytest`, `ruff`, `numpy`, `nbconvert`, or `nbformat`, stop and report the environment mismatch. Do not install dependencies unless the user explicitly asks.
- If a command requires filesystem, execution, or shell permission approval, request that approval explicitly and explain why it is needed.

## External-runtime preflight policy

<!-- pyxcybsim-external-runtime-preflight-v2 -->

- For tasks involving optional external runtimes, run a narrow preflight before broad execution when that runtime is load-bearing.
- External runtimes include, at minimum: R/PKNCA, rpy2, OpenModelica/OMPython, FMU/FMPy, Jupyter kernels, local LLM servers, and remote API-backed services.
- Use `tools/agent/preflight_runtime.py` whenever available.
- For selected external OpenModelica/FMU tutorial or golden-example validation, prefer `tools/agent/run_external_tutorials.py --mode fake-first`; use `--mode real-runtime` only after Modelica/FMU preflight, or report runtime skips explicitly.
- Examples:

  ```powershell
  conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py jupyter
  conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py r pknca
  conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
  conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py llm
  ```

- Use the same interpreter and shell path that will be used by the real validation command. An R/PKNCA notebook executed with `conda run --no-capture-output -n om_env` must preflight R/PKNCA from `conda run --no-capture-output -n om_env`, not from a different interactive VS Code kernel.
- If a preflight fails, stop before running expensive downstream work. Report the exact failing import, command, package, executable, or endpoint and the minimum user action needed.
- Do not bypass, stub, or weaken runtime-dependent branches such as PKNCA, Modelica, or FMU workflows unless the user explicitly requests a fallback mode.
- If an external runtime works in an interactive editor but fails in terminal validation, treat it as an environment mismatch. Do not claim the artifact is reproducibly validated until the terminal command succeeds or the limitation is explicitly documented.

## Artifact state and validation authority policy

<!-- pyxcybsim-artifact-state-v2 -->

- Treat files on disk as the authoritative project state.
- Do not rely on transient IDE buffers, live notebook kernels, interactive terminals, or partially rendered editor views as proof that a change is complete.
- Before editing files that may be open in VS Code, prefer reading the current file from disk and assume the user may need to close or revert any stale editor buffer.
- Do not instruct the user to overwrite external changes unless explicitly intended.
- Do not mix validation sources. A task is validated only by the requested command, test, export, notebook execution, or file check completing successfully against the saved files on disk.
- If validation fails, stop and report the exact command, exit status, log path, and error.
- If diagnostics are needed, prefer temporary external scripts under `notes/session-compress/`, `notes/agent-runs/`, or another clearly temporary project-local path.
- Delete temporary diagnostic scripts after use unless they are intentionally kept as reproducibility artifacts.
- Do not insert temporary diagnostic cells, debug print blocks, or exploratory code into notebooks or production modules unless the user explicitly requests that they remain in the artifact.
- Do not convert environment failures into project-code changes. First distinguish whether the failure is due to missing packages, shell activation, R/Modelica/FMUs, permissions, stale outputs, stale tests, or project logic.

## Documentation lifecycle policy

- Put durable design, architecture, scientific, validation, and maintained operational knowledge under `doc/`; use `notes/` for temporary work and execution evidence.
- At phase or investigation closure, promote durable content, archive historical content, or explicitly retain it as operational evidence. Do not leave a canonical decision only in a session handoff.
- Follow `doc/documentation_lifecycle.md` for authority, metadata, book-candidate, archive, and deletion rules.

## Política de revisión y publicación Git

- En cada campaña autorizada, preparar el cambio localmente, aplicar la
  validación canónica, obtener revisión independiente en el host, corregir
  hallazgos fundados y publicar mediante avance rápido verificado cuando
  exista autorización. Las pruebas canónicas y la revisión técnica o
  científica independiente son la evidencia principal de aceptación.
- La revisión técnica puede realizarse sin PR. Para cambios complejos o de
  alto riesgo, un PR temporal puede aportar una revisión inicial de Copilot
  y hasta dos ciclos focalizados de corrección y revisión. Evaluar sus
  sugerencias como hallazgos, evitar nuevas revisiones amplias de código
  sin cambios o de ediciones exclusivamente documentales y acotar la espera.
  Corregir los bloqueos fundados, documentar aplazamientos menores justificados
  y detener la publicación si persiste un defecto crítico o mayor.
- Preferir la publicación directa por avance rápido cuando el autor la haya
  autorizado para la campaña concreta. Respetar la protección de ramas y las
  reglas vigentes. El propietario o administrador puede autorizar una excepción
  administrativa disponible para esa campaña. Cada campaña requiere su propia
  autorización. Un PR de revisión opcional no exige otra aprobación
  administrativa cuando ya existe autorización válida de publicación directa.
- Antes de publicar directamente, verificar `main` remoto, la limpieza y
  ascendencia locales, la exclusión de cambios ajenos y todas las puertas de
  calificación. Usar la vía permitida de avance rápido con protección frente a
  concurrencia y confirmar el SHA remoto final. Prohibidos el `force-push`
  y la sobrescritura de trabajo concurrente. Tras una publicación directa
  separada, se puede cerrar el PR temporal conservando sus hallazgos y su
  resolución. Esta política no concede autorización de publicación.

## Prompt composition policy

- Treat prompt composition as layered:
  - model prompt sets the scientific model context
  - workflow prompt sets the working layer or review mode
  - overlay prompt refines the intent without changing the chosen workflow layer
  - action prompt controls whether to create, extend, or refactor notebook cells
- Do not silently switch workflow layers when several prompt files are active.
- When prompts are combined, preserve the workflow layer unless the user explicitly requests a change.
- If a review workflow is active, diagnose across all relevant layers before proposing edits.
- Prompt files should not duplicate long execution policies. They should refer back to these workspace instructions and to `tools/agent/` canonical commands.

## CybSim Modelica source boundary

- PyxCybSim external Modelica/FMU integration is a read/execution/binding flow: listing Modelica classes, calling OpenModelica/OMPython, exporting or running FMUs, and bridging external outputs into PyxCybSim datasets remain governed by `flow-sim-modelica.prompt.md` and `core/models_mo/`.
- CybSim Modelica source coding is a separate flow, activated only by `cybsim-*` prompts or an explicit user request to inspect, review, create, edit, or refactor CybSim `.mo` sources.
- Treat CybSim `.mo`, `package.mo`, and `package.order` files as Modelica/OpenModelica sources, not as PyxCybSim Python, `.modelspec`, or `.experimentspec` artifacts.
- Do not change PyxCybSim runtime or wrapper code to compensate for invalid CybSim Modelica source, and do not change CybSim Modelica source to compensate for PyxCybSim wrapper/runtime failures.

## Planning and implementation roadmaps

- When the user explicitly asks for a roadmap, implementation plan, phased plan, technical plan, design plan, next-phase plan, or phase definition, do not start implementation unless implementation is explicitly requested.
- A planning task is read-only by default. File edits are allowed only when the user explicitly asks to update roadmap, documentation, or prompt-system files.
- Produce a structured implementation roadmap that identifies affected architectural layers, distinguishes source artifacts from generated or derived artifacts, and defines each phase with objective, scope, editable files, read-only context files, contracts, tests, validation commands, acceptance criteria, risks, exclusions, and dependencies.
- Preserve scientific semantics, units, dimensions, matrix orientation, state/input ordering, observables, dose/event semantics, solver behavior, dataset columns, metrics definitions, public APIs, and execution policy unless a deliberate breaking change is explicitly requested.
- When appropriate, propose the next safe implementation prompt for the recommended first phase.

## Cross-layer notebook review policy

- Some notebook reviews necessarily span multiple layers.
- For failing notebooks or notebooks with scientifically suspicious results, inspect the whole notebook first and build a short map of the layers involved.
- Distinguish clearly between:
  - computational errors
  - API or orchestration errors
  - units or dimension errors
  - scientific or physiological plausibility issues
  - presentation or interpretation artifacts
  - stale outputs or stale tests
  - environment/runtime failures
- When fixing a notebook review issue, apply the smallest coherent set of edits across the affected cells.
- Preserve valid parts of the notebook and avoid broad rewrites unless explicitly requested.
- Reproduce failing notebooks with `tools/agent/run_notebook.py` before claiming that the issue is fixed, unless the user explicitly requests static analysis only.

## Tutorial-reference policy

- When a task names a tutorial notebook, inspect that notebook first and use it as the primary structural reference.
- Reuse project-compatible imports, naming patterns, and coding idioms from the referenced tutorial when appropriate.
- Do not copy large tutorial blocks verbatim when a shorter and clearer notebook cell is sufficient.
- If a referenced tutorial notebook is not found, state that explicitly and proceed conservatively.

## Required-source and blocked-action policy

<!-- pyxcybsim-required-source-v2 -->

- If the task cites a document, knowledge source, prompt file, notebook, module, paper, PDF, or dataset that is not available at the expected path, stop and ask the user to provide it. Do not silently approximate from memory or from unrelated sources.
- If a cited source is scientifically load-bearing, such as `CybSimPKMetrics.pdf` for metrics work, do not implement final mathematical behavior until the source has been inspected.
- If an important validation, command, file edit, import, or test cannot be executed, stop and report the blocked action, the exact error, and the minimum information or permission needed to continue.
- Distinguish clearly between: environment problems, stale tests, production-code regressions, missing sources, and permission limitations.
- Do not convert environment failures into code changes unless the failure is reproducibly caused by project code.

## Context-window and session handoff policy

<!-- pyxcybsim-context-handoff-v2 -->

- Monitor context usage during long agent tasks.
- When the task involves multiple modules, iterative debugging, or more than approximately 10-15 exchanges, assume the context limit may be approaching and proactively create a handoff note.
- Save the handoff note under `notes/session-compress/` using a descriptive, versioned Markdown filename. Never overwrite an existing handoff note.
- The handoff note must include:
  - task goal
  - architectural layers touched
  - files inspected
  - files modified
  - current tests and validation status
  - exact working commands
  - command/environment pitfalls
  - log paths under `notes/agent-runs/`
  - unresolved failures
  - missing sources
  - assumptions
  - next recommended step
- After writing the note, tell the user to start a new session and to use the continuation prompt file:

  ```text
  .github/prompts/session-handoff-continue.prompt.md
  ```

- Do not continue substantive implementation after the context-limit handoff unless the user explicitly instructs you to proceed in the same session.

## Communication and final reporting

- Be concise, technical, and explicit.
- When uncertain, state assumptions clearly.
- Prefer actionable next steps over generic explanations.
- At task completion, report:
  - files changed
  - architectural layer(s) affected
  - commands executed
  - exit codes
  - log paths
  - validation status
  - unresolved risks or intentionally deferred work
- Do not claim success for a notebook, test suite, export, or runtime workflow unless the corresponding saved-file validation command completed successfully.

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

## Editable install and import-origin policy

<!-- pyxcybsim-editable-install-v2 -->

Before running tests, notebooks, scripts, or any validation that imports project code, verify that the active Python environment imports `core` from the current repository checkout.

This check is required not only for newly created Git worktrees, but also after:
- switching branches;
- working from a different clone or copied repository folder;
- moving or renaming the repository directory;
- reinstalling or recreating the Conda environment;
- observing `ModuleNotFoundError: No module named 'core'`;
- observing imports that resolve to a different PyxCybSim checkout;
- any notebook/test failure that occurs before project logic is reached.

Run from the repository root:

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; import importlib.util; root=Path.cwd().resolve(); spec=importlib.util.find_spec('core'); print('repo_root=', root); print('core_origin=', None if spec is None else spec.origin); raise SystemExit(0 if spec is not None and str(Path(spec.origin).resolve()).startswith(str(root)) else 1)"
````
If this check fails, or if core resolves outside the current checkout, install the current repository into the active environment:

````powershell
conda run --no-capture-output -n om_env python tools/agent/install_editable.py --no-deps
````
If dependencies, extras, packaging metadata, or environment completeness may have changed, run the full editable install instead:

````powershell
conda run --no-capture-output -n om_env python tools/agent/install_editable.py
````
After installation, repeat the import-origin check. Do not run or interpret tests, notebooks, metrics, exports, or scientific results until core resolves to the current checkout.

Do not fix import-origin problems by:

- adding sys.path.insert(...) to notebooks or modules;
- using importlib.reload(...);
- mutating sys.modules;
- copying project modules between checkouts;
- relying on a live VS Code or Jupyter kernel where imports happen to work.

If import origin cannot be made to match the current checkout, stop and report:
- current working directory;
- active Python executable;
- core import origin, if any;
- editable package location from python -m pip show PyxCybSim, if available;
- exact command and exit code.

## Project-specific safeguards

- In PyxCybSim, preserve the separation between:
  - declarative model and experiment specifications
  - reusable model templates
  - realized systems
  - simulation specifications
  - execution engines
  - exported datasets and metrics
- Never silently convert or reinterpret time, amount, concentration, input rate, or state units.
- Do not merge orchestration concerns into model definitions.
- Do not merge `.experimentspec` parsing/lowering concerns into engines, datasets, metrics, or model modules.
- In notebooks, prefer examples that can later migrate into reusable modules.

## LTI-template conventions

- When a model template uses an explicit sentinel such as `UNSET`, preserve it for required parameters that still lack scientific values.
- Do not silently replace undefined required physiological or PK parameters with arbitrary defaults.
- For LTI templates, check the built realization with `is_hurwitz(...)` when the template or reference module uses that stability guardrail.
- Treat `Kext` as a generic extension concept:
  - often it adds a depot
  - but it may instead add extra tissues or compartments
  - or combine several extensions
- When a model is explicitly mammillary, preserve the mammillary core structure unless the user requests a more general topology.
- When a model is explicitly PBPK flow-limited, keep the amount-coordinate derivation visible and preserve the interpretation of perfusion, partition, free fraction, and intrinsic clearance.
