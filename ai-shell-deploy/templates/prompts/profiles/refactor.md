# Refactor profile for ai-shell/aider

## Mode

Behavior-preserving refactor.

## Objective

Improve code quality without changing scientific, numerical, API, unit, or execution semantics.

## Hard constraints

- Do not change behavior.
- Do not change numerical results.
- Do not change units, dimensions, time semantics, solver semantics, or route semantics.
- Do not modify unrelated files.
- Do not introduce new dependencies.
- Do not move concerns across PyxCybSim architectural layers.
- If behavior may change, stop and explain why.

## Required workflow

### 1. Read

Identify current behavior and contracts.

### 2. Plan

State the minimal refactor.

### 3. Edit

Apply only the planned changes.

### 4. Validate

Use canonical tools:

```powershell
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <relevant-test-paths>
```

If the refactor touches notebooks:

```powershell
conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace
```

### 5. Report

Report:

- files changed;
- behavior-preservation argument;
- command;
- exit code;
- log path.
