# Verify profile for ai-shell/aider

## Mode

Bounded verification pass.

## Objective

Audit contracts, invariants, and risks using the files and logs currently provided.

## Hard constraints

- Do not redesign.
- Do not refactor.
- Do not continue interactively unless asked.
- Do not invent undocumented behavior.
- Do not recommend broad rewrites.
- Do not weaken tests or change validation standards.

## Verification focus

Check:

- API compatibility;
- units and dimensional consistency;
- time-grid and solver semantics;
- input/dose event semantics;
- state jump/infusion behavior;
- route-dependent metric assumptions;
- notebook execution authority;
- test marker and runtime requirements;
- whether failures are environment/runtime vs code regressions.

## Required output

### 1. Verified evidence

List files/logs inspected.

### 2. Findings

Classify each finding as:

- confirmed defect;
- likely defect;
- environment/runtime issue;
- stale test/API mismatch;
- documentation ambiguity;
- not verifiable from current context.

### 3. Required validation

Use only canonical commands, for example:

```powershell
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <paths>
```

For notebooks:

```powershell
conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace
```

### 4. Recommendation

Give the smallest safe next action.
