# PyxCybSim agent execution tools

This package is intended to be copied into the repository root so that the final layout is:

```text
tools/
  __init__.py
  agent/
    __init__.py
    _common.py
    env_check.py
    preflight_runtime.py
    run_tests.py
    run_notebook.py
    inspect_notebook.py
```

All commands should be launched from the PyxCybSim repository root, preferably through `om_env`:

```powershell
conda run -n om_env python tools/agent/env_check.py
```

The scripts deliberately do not install dependencies and do not modify production code.
They write command logs under:

```text
notes/agent-runs/YYYY-MM-DD/
```

## 1. Environment check

```powershell
conda run -n om_env python tools/agent/env_check.py
conda run -n om_env python tools/agent/env_check.py --require excel
conda run -n om_env python tools/agent/env_check.py --require r --require fmu
```

Default required checks cover the project package, scientific stack, pytest, and notebook execution packages.
Optional groups can be made required with `--require`.

## 2. External runtime preflights

```powershell
conda run -n om_env python tools/agent/preflight_runtime.py jupyter
conda run -n om_env python tools/agent/preflight_runtime.py r rpy2 pknca
conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run -n om_env python tools/agent/preflight_runtime.py llm
```

For R/PKNCA, the script first tries the project utility `core.models_r.utils_r_system` to detect a clean R execution context.

## 3. Test execution

```powershell
conda run -n om_env python tools/agent/run_tests.py --scope sandbox
conda run -n om_env python tools/agent/run_tests.py --scope sandbox-integration --paths tests/test_input_compiler_and_state_jumps.py
conda run -n om_env python tools/agent/run_tests.py --scope r --paths tests/test_utils_r_system.py
conda run -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_fmu_interface.py tests/test_fmu_run_smoke.py
```

Scope-to-marker mapping:

| Scope | Pytest marker expression |
|---|---|
| `sandbox` | `sandbox and not slow` |
| `sandbox-integration` | `sandbox and integration and not slow` |
| `notebook` | `notebook and not slow` |
| `r` | `r and not slow` |
| `modelica` | `modelica and not slow` |
| `llm` | `llm and not slow` |
| `external` | `(r or modelica or llm) and not slow` |
| `safe` | `not r and not modelica and not llm and not slow` |
| `all` | `not slow` |

External scopes run preflights automatically unless `--preflight never` is passed.

## 4. Notebook execution

```powershell
conda run -n om_env python tools/agent/run_notebook.py experiments/VdStudy/Vdis_BjornssonFull.ipynb --clear-first --inplace
```

Useful variants:

```powershell
# Use a specific kernel name
conda run -n om_env python tools/agent/run_notebook.py path/to/notebook.ipynb --clear-first --kernel python3

# Preflight PKNCA before execution
conda run -n om_env python tools/agent/run_notebook.py path/to/notebook.ipynb --clear-first --preflight r --preflight pknca

# Execute to a separate notebook artifact instead of in-place
conda run -n om_env python tools/agent/run_notebook.py path/to/notebook.ipynb --clear-first --no-inplace --output notes/agent-runs/executed.ipynb
```

By default, `run_notebook.py` executes in-place, because that is the intended full-validation authority for saved notebooks.
For `--no-inplace`, `--clear-first` clears only a temporary copy, not the source notebook.

## 5. Notebook inspection

```powershell
conda run -n om_env python tools/agent/inspect_notebook.py path/to/notebook.ipynb --errors --large-outputs
conda run -n om_env python tools/agent/inspect_notebook.py path/to/notebook.ipynb --cells
```

The inspection script never modifies the notebook. It returns exit code 1 if error outputs are present.

## Agent reporting contract

When an agent uses these tools, its final report should include:

- exact command;
- exit code;
- log path;
- preflight status when external runtimes are involved;
- whether validation was full notebook execution or targeted pytest execution.
