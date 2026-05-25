# Plan profile for ai-shell/aider

## Mode

Architectural analysis and planning only.

## Hard constraints

- Do not edit files.
- Do not ask for more files if a best-effort plan can be produced from current context.
- Do not expand scope beyond the user's task.
- Do not speculate; mark missing evidence explicitly as `not verified from current context`.

## Required output structure

### 1. Verified scope

List files used as evidence.

### 2. Layer map

Identify affected layers:

- foundations
- domain models
- scenarios/inputs
- scenarios/execution
- datasets/export
- metrics/R integration
- tools/agent or developer tooling

### 3. Pipeline impact

Trace affected data flow:

```text
dose_events -> compiled inputs -> SimulationManager / runners -> datasets -> metrics
```

Use only the parts relevant to the task.

### 4. Proposed changes

Give the minimal coherent set of changes.

### 5. Validation plan

Use canonical tools only. Select the narrowest valid scope:

```powershell
conda run -n om_env python tools/agent/env_check.py
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <paths>
conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace
```

If external runtimes are involved:

```powershell
conda run -n om_env python tools/agent/preflight_runtime.py r pknca
conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu
```

### 6. Risks and non-goals

State what must not be changed.
