# PyxCybSim core + operational conventions for ai-shell/aider

This file is the terminal/aider profile bridge for PyxCybSim.

## Canonical source of truth

The canonical project instructions are:

- `.github/copilot-instructions.md`
- `.github/prompts/*.prompt.md`
- `doc/guia_operativa_agentes_pyxcybsim.md`
- `tools/agent/*.py`

Do not duplicate workflow-specific rules here. This file only defines the stable
project invariants that every ai-shell/aider session must respect.

## Architectural invariants

Preserve strict separation between:

- model definition
- system instantiation
- numerical execution
- scenario/input compilation
- orchestration and sweeps
- datasets/export
- metrics computation
- integrations and developer tooling

Reason using the pipeline:

```text
dose_events -> compiled inputs -> SimulationManager / runners -> datasets -> metrics
```

Do not move orchestration, dataset, or metrics concerns into model modules. Do not
move model-definition concerns into execution engines.

## Scientific invariants

- Do not invent PK, PD, PBPK, or numerical assumptions.
- Preserve units, dimensions, time semantics, solver semantics, and statistical meaning.
- Preserve API contracts unless the task explicitly authorizes a breaking change.
- Distinguish implementation defects from scientific/modeling assumptions.
- Prefer minimal, reviewable changes.

## Operational layer

If a canonical tool exists under `tools/agent/`, use it instead of composing an
ad-hoc equivalent command.

Preferred command prefix:

```powershell
conda run -n om_env python tools/agent/<tool>.py ...
```

Canonical tools:

- `tools/agent/env_check.py`
- `tools/agent/preflight_runtime.py`
- `tools/agent/run_tests.py`
- `tools/agent/run_notebook.py`
- `tools/agent/inspect_notebook.py`

Never claim validation from a live VS Code/Jupyter kernel, stale outputs, or
transient terminal state. Validation must be against saved files on disk.

When a validation command is run, report:

- exact command
- exit code
- log path
- failing test/cell or relevant log tail
- classification of failure: environment, stale test/API mismatch, code regression,
  missing source, runtime dependency, or permission/path issue.

## Prompt tree policy

The `.github/prompts` tree contains workflow prompts. ai-shell/aider profiles
should not replicate those prompts. For workflow-specific tasks, load the
appropriate `.github/prompts/*.prompt.md` as a read-only file using either:

```powershell
ai-plan "...task..." -ReadFiles .github\prompts\flow-metrics-lti.prompt.md
```

or, inside interactive aider:

```text
/read .github/prompts/flow-metrics-lti.prompt.md
```

Use `ai-shell/prompts/profiles/*.md` only to select terminal mode:

- `ask`: explanation only
- `plan`: planning only
- `verify`: bounded verification
- `refactor`: behavior-preserving refactor
- `architect`: design first, then controlled implementation
