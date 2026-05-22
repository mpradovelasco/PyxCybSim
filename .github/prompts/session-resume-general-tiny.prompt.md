---
description: Minimal resume prompt with automatic file naming and enforced session persistence.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/session-resume-general-tiny.prompt.md`.
- Short reference alias: `/session-resume-general-tiny`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/session-resume-general-tiny.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.
- Use canonical `tools/agent/` scripts for validation when applicable.


Use this prompt for the fastest possible continuation with minimal context.
If more structure or traceability is needed, use `session-resume-general-short.prompt.md`.

## Execution rules

1. Read the referenced files first.
2. Do NOT guess missing context. If critical info is missing, STOP and say exactly what is missing.
3. Preserve unless explicitly requested otherwise:
   - API contracts
   - units
   - numerical behavior
4. Apply minimal diff:
   - change only what is necessary
   - do not refactor unrelated code
5. Continue ONLY from the stated `Pendiente`.

---

## Session state

Objetivo: [goal]  
Hecho: [done]  
Pendiente: [next exact step]  
Archivos: [path1], [path2]  
Verificación: [canonical tools/agent command, log path, exit code | not run]  
Restricciones: [minimal diff, preserve API, preserve units]

---

## Instruction to Copilot

Continue from this state.

- Inspect the files
- Validate constraints
- Execute the pending step with minimal changes
- If context is insufficient, STOP and report exactly what is missing

---

## Persistence (MANDATORY)

After execution:

1. Generate a minimal summary with:
   - Objetivo
   - Hecho
   - Pendiente
   - Archivos
   - Verificación: canonical `tools/agent/` command, log path, exit code, or `not run`
   - Restricciones
2. Derive the filename automatically from the content:
   - date = today unless the task already establishes a session date
   - `area-topic` = short lowercase slug inferred from objective and files
   - `scope` = one of: `notebook`, `model`, `sim`, `metrics`, `dataset`, `study`, `tests`, `docs`, `infra`, `review`, `debug`
3. Save to:

```text
notes/copilot-sessions/YYYY-MM-DD_area-topic_scope.md
```

4. Create the folder if needed.
5. Do NOT overwrite existing files. If needed, append `-v2`, `-v3`, etc.
6. Report the exact saved path.

## Filename generation rules

- Use only lowercase letters, numbers, and hyphens.
- Keep `area-topic` short, concrete, and stable.
- Base `scope` on the actual task that was continued.
