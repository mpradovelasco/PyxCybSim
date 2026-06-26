# AGENTS.md — PyxCybSim

## Canonical project instructions

Read and follow:

- `.github/copilot-instructions.md`
- `doc/guia_operativa_agentes_pyxcybsim.md`

## Codex Windows runtime

Validated native-Windows configuration for this repository:

```toml
sandbox_mode = "workspace-write"

[windows]
sandbox = "elevated"
```

The restricted sandbox user may not always access the real workspace path or Conda directly. If repository-local validation, pytest, notebook execution, code generation, environment checks, or helper tools fail with `Access denied`, `Set-Location denied`, `conda.exe` denied, or `CreateProcessWithLogonW failed: 5`, retry with Codex managed escalation before treating the failure as a project-code problem.

Successful execution through managed escalation is normal operation when the command runs from the repository root, uses `om_env`, preserves `workspace-write`, and leaves `git status --short` clean. Do not switch to `danger-full-access` or weaken filesystem permissions as a routine workaround.

## Prompt workflow policy

Workflow prompt files live in:

- `.github/prompts/*.prompt.md`

Do not duplicate or rewrite those prompts. When a task names a workflow, read the corresponding `.github/prompts/*.prompt.md` file and apply it.

## Planning roadmap policy

When a user asks for a roadmap, phased implementation plan, technical plan, next-phase plan, or phase definition, treat the task as read-only planning unless implementation is explicitly requested. Prefer `.github/prompts/action-plan-roadmap.prompt.md` with the dominant `flow-*` prompt, and preserve the PyxCybSim layer and scientific contracts defined in `.github/copilot-instructions.md`.

## Declarative source policy

PyxCybSim has two declarative source families:

- model specifications: `core/models_py/model_specs/*.modelspec` with implementation under `core/models_py/specs/`;
- experiment specifications: `.experimentspec` sources lowered through `core/scenarios/experiment_specs/`.

Treat these files as source declarations, not Python. Do not repair generated or lowered artifacts when the declaration, parser, validator, lowering layer, or binding layer is the root cause.


## Validation policy

Use canonical wrappers under `tools/agent/`.

Do not replace them with ad-hoc `pytest` or `nbconvert` commands unless explicitly requested.

For `.modelspec` or `core/models_py/specs` changes, prefer focused `tests/test_model_spec_*.py` validation. For `.experimentspec` or `core/scenarios/experiment_specs` changes, prefer focused `tests/test_experiment_spec_*.py` validation. Use `tools/agent/run_tests.py` with the narrowest relevant paths.


Typical commands:

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first
```

Use `run_external_tutorials.py --mode fake-first` for selected external OpenModelica/FMU tutorial and golden-example validation. Use `preflight_runtime.py modelica fmu` before `run_external_tutorials.py --mode real-runtime`.

If a validation command needs filesystem or execution permission, use managed escalation and keep the command otherwise unchanged.

## Worktree environment rule

If this task is running in a new Git worktree or a checkout path different from the installed editable package, run:

```powershell
conda run --no-capture-output -n om_env python tools/agent/install_editable.py --no-deps
```

Use the same command without `--no-deps` when dependencies or extras changed:

```powershell
conda run --no-capture-output -n om_env python tools/agent/install_editable.py
```

Never repair worktree import issues with notebook-local import hacks, `importlib.reload`, `sys.path.insert`, or manual file copying.
