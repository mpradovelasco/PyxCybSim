---
description: Close a development session and persist a structured, reproducible technical summary.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/session-close-general.prompt.md`.
- Short reference alias: `/session-close-general`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/session-close-general.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.
- Use canonical `tools/agent/` scripts for validation when applicable.


Use this prompt at the END of any development session (code, tooling, architecture, debugging, or notebooks).

---

## Language requirement (MANDATORY)

- The entire output MUST be written in English.
- Do NOT mix languages under any circumstances.

---

## Objectives

- capture the exact current state of the system
- preserve decisions and validated behavior
- make the next session immediately actionable
- generate a reusable technical handoff note

---

## Analysis rules (STRICT)

1. Analyze the full conversation and actions performed.
2. Identify:
   - main task or problem
   - affected system layers
   - current execution status: `working` | `partial` | `failing`
3. Do NOT modify any files.
4. Be concise, technical, and operational (no narrative or verbosity).

---

## Extract

### Core state
- Objective
- Area:
  `tooling | architecture | foundations | model | module | simulation | dataset | metrics | integration | tests | docs | infra | review | debug`

### Progress
- Implemented:
- Validated (only explicit commands or observed behavior):
- Fixed assumptions:

### Issues
- Remaining errors:
- Fragile components:
- Missing information:

### Decisions (IMPORTANT)
- Architectural decisions
- Interface/API changes
- Tooling configuration (ai-shell, aider, profiles, etc.)

### Key files
Only include relevant files:
- modified scripts
- config files
- modules involved

### Module-task notes (when applicable)
For any Python module creation, review, extension, or revision, also capture:
- Module path and architectural layer.
- Module responsibility and explicit non-responsibilities.
- Public API added, preserved, or intentionally not exposed.
- Upstream/downstream dependencies inspected.
- Unit, dimension, and numerical contracts affected.
- Tests added, updated, missing, or explicitly not run.
- Validation commands needed for the next session.

### Validation commands (MANDATORY)
Provide minimal commands to verify correctness in the next session.

Examples:
- `conda run -n om_env python tools/agent/env_check.py`
- `conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <focused-test-path>`
- `conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace`
- `conda run -n om_env python tools/agent/preflight_runtime.py r pknca`
- other specific project scripts only when the task requires them

Commands must be:
- executable
- minimal
- sufficient to detect regressions

### Constraints
- architecture boundaries
- environment constraints (PS 5.1 / PS7, shell reload, etc.)
- unit system (if relevant)
- minimal-diff expectations

### Next step (CRITICAL)
Must be:
- a single step
- concrete
- executable
- minimal (one iteration)
- aligned with current state

---

## Persistence (MANDATORY)

Save to:

notes/dev-sessions/YYYY-MM-DD_area-topic.md

### Filename rules

- YYYY-MM-DD = current session date
- area-topic = short lowercase slug derived from:
  - main task
  - main technical focus
- allowed characters: [a-z0-9-]
- avoid generic names
- if exists: append -v2, -v3, etc.

---

## Output format (STRICT)

Date: [YYYY-MM-DD]  
Area: [area]  
Topic: [slug]

Objective:
[1–2 lines]

State:
- Done:
- Validated:
- Pending:

Issues:
- ...

Decisions:
- ...

Files:
- ...

Validation:
- command 1
- command 2

Constraints:
- ...

Next step:
- ...

Notes:
- (optional, only if technically relevant)
