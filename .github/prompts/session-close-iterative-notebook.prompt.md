---
description: Close an iterative notebook session and persist a reusable summary with automatic file naming.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/session-close-iterative-notebook.prompt.md`.
- Short reference alias: `/session-close-iterative-notebook`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/session-close-iterative-notebook.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.
- Use canonical `tools/agent/` scripts for validation when applicable.


Use this prompt at the END of an iterative notebook workflow.

## Goals

- capture the current notebook state
- make the next iteration reproducible
- persist a clean reusable handoff note

## Analysis rules

1. Inspect the full notebook before writing the summary.
2. Identify:
   - current modeling layer(s)
   - execution status (`runs`, `errors`, or `scientifically inconsistent`)
   - most relevant supporting modules or files
3. Do NOT modify the notebook unless the user explicitly asks for edits.
4. Prefer a concise operational summary over narrative explanation.

## Extract

### Core state
- Objective
- Current stage (`model`, `sim`, `metrics`, `dataset`, `study`, `review`, or `debug`)

### Progress
- What already works
- What has been validated
- Canonical `tools/agent/` commands run, with log paths and exit codes
- What assumptions are now fixed

### Issues
- computational errors
- domain inconsistencies
- missing context or unresolved decisions

### Next step (CRITICAL)
The next step must be:
- concrete
- executable
- minimal
- appropriate for the next iteration

### Key files
- notebook path
- supporting module paths

### Constraints
- units
- architecture
- solver assumptions
- minimal-diff expectations for the next turn

---

## Instruction to Copilot

Produce a clean session summary for the current notebook iteration.

---

## Persistence (MANDATORY)

Save the summary to:

```text
notes/copilot-sessions/YYYY-MM-DD_area-topic_notebook.md
```

But derive `YYYY-MM-DD_area-topic_notebook.md` automatically from the content:

1. `YYYY-MM-DD` = today or the current session date if already established
2. `area-topic` = short lowercase slug inferred from:
   - notebook topic
   - main model or metric under study
   - the actual focus of the current iteration
3. If the computed name already exists, append `-v2`, `-v3`, etc.
4. Create the folder if needed.
5. Report the exact saved path.

## Filename generation rules

- Use only lowercase letters, numbers, and hyphens.
- Keep the slug stable across nearby iterations unless the focus clearly changes.
- Prefer technical names: model, metric, dataset, or study target.
- Avoid generic names such as `work`, `update`, `session`, or `notebook2`.

---

## Output format

Fecha: [YYYY-MM-DD]  
Tema: [short topic]  
Objetivo: [current notebook goal]

Estado actual:
- Hecho:
- Pendiente:
- Problemas:

Contexto:
- Notebook:
- Archivos:
- Validación: [canonical command, log path, exit code | not run]

Restricciones:
- [units / architecture / solver / minimal diff]

Notas:
- [technical decisions or validation notes]
- [remaining validation limitations, if any]
