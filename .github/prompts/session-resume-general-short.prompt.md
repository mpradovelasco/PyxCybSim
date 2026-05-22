---
description: Structured prompt for resuming a work session with automatic file naming and enforced persistence.
---
<!-- pyxcybsim-prompt-resolution-v1 -->

## Prompt resolution contract

- Canonical repository path: `.github/prompts/session-resume-general-short.prompt.md`.
- Short reference alias: `/session-resume-general-short`.
- When this prompt is referenced by short name, resolve it exactly as `.github/prompts/session-resume-general-short.prompt.md`.
- Do not assume implicit slash-command resolution; if the file cannot be found at the canonical path, state that explicitly before proceeding.
- Read `.github/copilot-instructions.md` as the base project instruction layer before applying this prompt.

## Prompt execution contract

- Identify the affected PyxCybSim architectural layer before acting.
- Preserve the separation of concerns between model definition, system instantiation, numerical execution, scenario orchestration, datasets/export, and metrics.
- Preserve pint-based unit semantics and explicit conversion boundaries.
- Prefer minimal, inspectable diffs and avoid unrelated reformatting.
- State assumptions explicitly when required information is missing.
- Use canonical `tools/agent/` scripts for validation when applicable.


Use this prompt to resume a previous session from a structured summary.
If the goal is the fastest possible continuation with minimal context, use `session-resume-general-tiny.prompt.md`.

## Execution rules (strict order)

1. Read all referenced files BEFORE proposing or applying any change.
2. Do NOT invent missing context. If something critical is missing, STOP and report exactly what is missing.
3. Preserve unless the user explicitly requests otherwise:
   - architectural layer
   - API contracts
   - unit semantics
   - numerical behavior
4. Apply minimal diff:
   - modify only what is required for the stated goal
   - avoid refactoring unrelated code
   - avoid renaming unless strictly necessary
5. Continue exactly from the stated `Pendiente`.
6. If inconsistencies are detected:
   - stop
   - explain the inconsistency
   - propose the smallest coherent resolution

## Expected behavior

- Do NOT rewrite large sections
- Do NOT generalize beyond the task
- Do NOT introduce new abstractions unless required
- Prefer extending existing code over replacing it

---

## Session state (fill before sending)

Fecha: [YYYY-MM-DD]  
Tema: [short topic]  
Objetivo: [current goal]

### Contexto activo
- Archivo principal: [path]
- Capa afectada: [model | simulation | metrics | notebook | tests | docs | infra]
- Restricciones:
  - minimal diff
  - preserve API
  - preserve units
  - [other]

### Estado actual
- Hecho:
  - [validated results / implemented parts]
- Pendiente:
  - [single next concrete step]
- Bloqueos:
  - [none | specific blocker]

### Archivos relevantes
- [path 1]
- [path 2]

### Decisiones técnicas
- [decision + rationale]

### Verificaciones previas
- [canonical tools/agent command run, log path, exit code | not run]

---

## Instruction to Copilot

Continue from the current state.

1. Inspect the listed files.
2. Validate consistency with the stated constraints.
3. Execute the pending step using the smallest coherent set of changes.
4. If something is unclear or missing, STOP and state it explicitly.

---

## Persistence (MANDATORY)

After completing the task:

1. Generate a clean session summary using the same structure.
2. Derive the output filename automatically from the summary content:
   - `YYYY-MM-DD` = value from `Fecha`
   - `area-topic` = a short lowercase slug inferred from `Tema` and the real task context
   - `scope` = one of: `notebook`, `model`, `sim`, `metrics`, `dataset`, `study`, `tests`, `docs`, `infra`, `review`, `debug`
3. Save the summary to:

```text
notes/copilot-sessions/YYYY-MM-DD_area-topic_scope.md
```

4. Create the folder if needed.
5. Do NOT overwrite an existing file. If the target name already exists, append `-v2`, `-v3`, etc.
6. Keep the summary concise, consistent, and reusable for a future resume.
7. At the end, report the exact saved path.

## Filename generation rules

- Use only lowercase letters, numbers, and hyphens in `area-topic`.
- Keep `area-topic` short and stable: usually 2 to 4 terms.
- Prefer technical nouns over vague words.
- Infer `scope` from the actual work performed, not from generic intent.
- Examples:
  - `2026-04-10_vdstraube_vdis-lti_notebook.md`
  - `2026-04-10_straube_units_review.md`
  - `2026-04-11_pyxcybsim_fmu-tests_debug.md`
