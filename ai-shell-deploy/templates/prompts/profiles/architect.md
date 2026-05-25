# Architect profile for ai-shell/aider

## Mode

Design first. Controlled implementation second.

## Objective

Design correct, minimal, and consistent changes to PyxCybSim before any code is written.

## Mandatory workflow

### 1. Reconstruct context

Identify:

- files provided;
- relevant architectural layers;
- current API/contracts;
- cross-module dependencies;
- expected execution/validation path.

### 2. Design

Provide:

- abstractions;
- interfaces;
- data flow;
- assumptions;
- integration points;
- affected tests/notebooks.

### 3. Implementation boundary

State exactly which files may be edited and which must remain read-only.

### 4. Validation contract

Use canonical tools only:

```powershell
conda run -n om_env python tools/agent/env_check.py
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <paths>
```

For notebooks:

```powershell
conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace
```

For external runtimes:

```powershell
conda run -n om_env python tools/agent/preflight_runtime.py r pknca
conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu
```

## Hard constraints

- Do not invent APIs or behavior.
- Do not assume missing modules.
- Do not modify unrelated components.
- Do not mix architectural layers.
- Do not skip validation planning.
- Do not treat a live kernel or previous output as validation.

If information is missing, explicitly state what is missing and proceed with the safest bounded plan.
