# AGENTS.md — PyxCybSim

## Canonical project instructions

Read and follow:

- `.github/copilot-instructions.md`
- `doc/guia_operativa_agentes_pyxcybsim.md`

## Prompt workflow policy

Workflow prompt files live in:

- `.github/prompts/*.prompt.md`

Do not duplicate or rewrite those prompts. When a task names a workflow, read the corresponding `.github/prompts/*.prompt.md` file and apply it.

## Validation policy

Use canonical wrappers under `tools/agent/`.

Do not replace them with ad-hoc `pytest` or `nbconvert` commands unless explicitly requested.

Typical commands:

```powershell
conda run -n om_env python tools/agent/env_check.py
conda run -n om_env python tools/agent/run_tests.py --scope sandbox
conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace
````

## Worktree environment rule

If this task is running in a new Git worktree or a checkout path different from the installed editable package, run:

```powershell
conda run -n om_env python tools/agent/install_editable.py --no-deps
````

Use 
````powershell
tools/agent/install_editable.py without --no-deps
````
when dependencies or extras changed.

Never repair worktree import issues with notebook-local import hacks, importlib.reload, sys.path.insert, or manual file copying.